import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import 'network.dart';
import 'web_page.dart';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';

const searchEndpoint =
    'https://dfm-mimir-feedback.dfm-mimir-feedback.workers.dev/v1/search';
const defaultSearxngEndpoint = 'http://130.225.164.228:8000/search/search';

enum SearchProvider { mimir, searxng }

const searchCredentialName = 'mimir-search-key';

class WebSearchController extends ChangeNotifier {
  WebSearchController({
    FlutterSecureStorage? storage,
    Uri? endpoint,
    http.Client Function()? clientFactory,
  }) : clientFactory =
           clientFactory ??
           (() => createNetworkClient(
             requestTimeout: const Duration(seconds: 60),
           )),
       storage =
           storage ??
           const FlutterSecureStorage(
             mOptions: MacOsOptions(usesDataProtectionKeychain: false),
           ),
       endpoint = endpoint ?? Uri.parse(searchEndpoint);
  final FlutterSecureStorage storage;
  final Uri endpoint;
  final http.Client Function() clientFactory;
  bool enabled = false, pageReadingEnabled = false, busy = false;
  String _key = '';
  SearchProvider provider = SearchProvider.searxng;
  String searxngEndpoint = defaultSearxngEndpoint;
  bool get configured => provider == SearchProvider.searxng
      ? validEndpoint(searxngEndpoint)
      : _key.isNotEmpty;

  static bool validEndpoint(String value) {
    final uri = Uri.tryParse(value);
    return uri != null &&
        (uri.scheme == 'http' || uri.scheme == 'https') &&
        uri.host.isNotEmpty &&
        uri.userInfo.isEmpty &&
        !uri.hasFragment;
  }

  void configureProvider(SearchProvider value, String url) {
    url = url.trim();
    if (!validEndpoint(url)) {
      throw const FormatException(
        'Enter an HTTP or HTTPS search URL without credentials or a fragment.',
      );
    }
    cancel();
    provider = value;
    searxngEndpoint = url;
    notifyListeners();
  }

  void restoreSettings(Map<String, dynamic> data) {
    pageReadingEnabled = data['pageReadingEnabled'] == true;
    provider = data['searchProvider'] == 'mimir'
        ? SearchProvider.mimir
        : SearchProvider.searxng;
    final url = data['searxngEndpoint'];
    searxngEndpoint = url is String && validEndpoint(url)
        ? url
        : defaultSearxngEndpoint;
  }

  // The app's Mimir credential only; Jina credentials stay in the Worker.
  String get configuredKey => _key;
  String? message;
  Future<void>? _loading;
  NetworkSession? _client;
  int _revision = 0;
  static bool validKey(String value) =>
      RegExp(r'^mimir_[a-f0-9]{6,128}$').hasMatch(value);

  Future<void> load() => _loading ??= _load();
  Future<void> _load() async {
    try {
      _key = await storage.read(key: searchCredentialName) ?? '';
    } catch (_) {
      message = 'Secure key storage is unavailable. You can use a key for this session.';
    }
    notifyListeners();
  }

  Future<void> setKey(String value, {required bool remember}) async {
    await load();
    value = value.trim();
    if (value.isNotEmpty && !validKey(value)) {
      throw const FormatException(
        'Use mimir_ followed by 6–128 lowercase hexadecimal characters.',
      );
    }
    _key = value;
    message = null;
    try {
      if (remember && value.isNotEmpty) {
        await storage.write(key: searchCredentialName, value: value);
      } else {
        await storage.delete(key: searchCredentialName);
      }
    } catch (_) {
      message = 'Key changed for this session only. Secure storage could not be updated.';
    }
    notifyListeners();
  }

  void setEnabled(bool value) {
    enabled = value;
    if (!value) cancel();
    notifyListeners();
  }

  Future<List<Map<String, String>>> search(String query) async {
    if (!enabled) throw StateError('Enable online search in settings first.');
    if (busy) throw StateError('A search is already running.');
    query = query.trim();
    if (query.isEmpty || query.length > 2000) {
      throw const FormatException('Enter a query of 1–2000 characters.');
    }
    final revision = _revision;
    if (provider == SearchProvider.mimir) await load();
    if (revision != _revision) throw StateError('Search cancelled.');
    if (busy) throw StateError('A search is already running.');
    if (!configured) {
      throw StateError('Configure the search provider in settings first.');
    }
    if (!enabled) throw StateError('Online search is off.');
    busy = true;
    notifyListeners();
    final client = NetworkSession(clientFactory());
    _client = client;
    final searxng = provider == SearchProvider.searxng;
    final timer = Timer(const Duration(seconds: 60), () => client.close());
    try {
      final uri = searxng ? Uri.parse(searxngEndpoint) : endpoint;
      final response = await client.send(
        searxng ? 'GET' : 'POST',
        searxng
            ? uri.replace(
                queryParameters: {
                  ...uri.queryParameters,
                  'q': query,
                  'format': 'json',
                },
              )
            : uri,
        headers: searxng
            ? {'accept': 'application/json'}
            : {
                'content-type': 'application/json',
                'authorization': 'Bearer $_key',
              },
        body: searxng ? null : utf8.encode(jsonEncode({'query': query})),
      );
      if (response.statusCode != 200) {
        throw StateError(switch (response.statusCode) {
          401 =>
            searxng
                ? 'This SearXNG instance requires authentication.'
                : 'Search key is invalid or disabled.',
          403 =>
            searxng
                ? 'SearXNG denied the request. Check that JSON search is enabled on this instance.'
                : 'Search access denied.',
          429 => 'Search limit reached. Please try again later.',
          _ => 'Search is unavailable. Please try again later.',
        });
      }
      final bytes = <int>[];
      await for (final chunk in response.stream) {
        if (bytes.length + chunk.length > (searxng ? 1048576 : 65536)) {
          throw const FormatException('Search response too large.');
        }
        bytes.addAll(chunk);
      }
      final data = jsonDecode(utf8.decode(bytes)) as Map<String, dynamic>;
      final results = data['results'];
      if (results is! List) {
        throw const FormatException('Missing search results.');
      }
      final normalized = <Map<String, String>>[];
      for (final result in results) {
        if (result is! Map ||
            result['title'] is! String ||
            result['url'] is! String) {
          continue;
        }
        final url = result['url'] as String;
        final resultUri = Uri.tryParse(url);
        if (resultUri == null ||
            !['http', 'https'].contains(resultUri.scheme) ||
            resultUri.host.isEmpty ||
            resultUri.userInfo.isNotEmpty ||
            url.length > 4000) {
          continue;
        }
        final description = result[searxng ? 'content' : 'description'];
        String bounded(String text, int length) =>
            text.length > length ? text.substring(0, length) : text;
        normalized.add({
          'title': bounded(result['title'] as String, 500),
          'url': bounded(url, 4000),
          'description': bounded(
            description is String ? description : '',
            4000,
          ),
        });
        if (normalized.length == 5) break;
      }
      if (revision != _revision || !enabled) {
        throw StateError('Search cancelled.');
      }
      return normalized;
    } on StateError {
      rethrow;
    } catch (_) {
      throw StateError('Search failed. Check your connection and try again.');
    } finally {
      timer.cancel();
      client.close();
      _client = null;
      busy = false;
      notifyListeners();
    }
  }

  void setPageReadingEnabled(bool value) {
    pageReadingEnabled = value;
    if (!value) cancel();
    notifyListeners();
  }

  Future<Map<String, Object>> readPage(String url) async {
    if (!pageReadingEnabled) {
      throw StateError('Enable web page reading in settings first.');
    }
    if (busy) throw StateError('A web request is already running.');
    final revision = _revision;
    busy = true;
    notifyListeners();
    final client = NetworkSession(clientFactory());
    _client = client;
    final timer = Timer(const Duration(seconds: 60), client.close);
    try {
      final result = await readWebPage(client, url);
      if (revision != _revision || !pageReadingEnabled) {
        throw StateError('Page reading cancelled.');
      }
      return result;
    } finally {
      timer.cancel();
      client.close();
      _client = null;
      busy = false;
      notifyListeners();
    }
  }

  void cancel() {
    _revision++;
    _client?.close();
  }
}
