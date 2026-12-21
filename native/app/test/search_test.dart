import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/io_client.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:flutter_test/flutter_test.dart';
import 'package:flutter/material.dart';
import 'package:dfm_mimir/search_view.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:dfm_mimir/search.dart';
import 'package:dfm_mimir/models.dart';
import 'package:dfm_mimir/store.dart';

import 'widget_test.dart' show FakeEngine;
import 'network_test.dart' show PendingClient;

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  test(
    'SearXNG defaults without enabling networking; explicit provider persists',
    () {
      final search = WebSearchController();
      expect(search.provider, SearchProvider.searxng);
      expect(search.enabled, false);
      expect(search.pageReadingEnabled, false);
      search.restoreSettings({});
      expect(search.provider, SearchProvider.searxng);
      search.restoreSettings({'searchProvider': 'mimir'});
      expect(search.provider, SearchProvider.mimir);
      search.restoreSettings({'searchProvider': 'searxng'});
      expect(search.provider, SearchProvider.searxng);
    },
  );
  const testKey = 'mimir_0123456789abcdef';
  setUp(() => FlutterSecureStorage.setMockInitialValues({}));
  testWidgets('saved and edited keys are masked and can be revealed', (
    tester,
  ) async {
    FlutterSecureStorage.setMockInitialValues({searchCredentialName: testKey});
    final search = WebSearchController()
      ..configureProvider(SearchProvider.mimir, defaultSearxngEndpoint);
    Widget settings() => MaterialApp(
      home: Scaffold(
        body: SingleChildScrollView(
          child: SearchSettings(search: search, onChanged: () {}),
        ),
      ),
    );
    await tester.pumpWidget(settings());
    await tester.pumpAndSettle();
    expect(find.byType(TextField), findsNothing);
    expect(find.text('Save search key'), findsNothing);
    await tester.tap(find.text('Allow online search'));
    await tester.pumpAndSettle();
    TextField field() => tester.widget<TextField>(find.byType(TextField));
    expect(field().controller!.text, testKey);
    expect(field().obscureText, true);
    expect(field().obscuringCharacter, '*');
    await tester.tap(find.byTooltip('Show search key'));
    await tester.pump();
    expect(field().obscureText, false);
    const replacement = 'mimir_abcdef012345';
    await tester.enterText(find.byType(TextField), replacement);
    await tester.tap(find.byTooltip('Hide search key'));
    await tester.pump();
    expect(field().obscureText, true);
    expect(field().controller!.text, replacement);
    await tester.tap(find.text('Allow online search'));
    await tester.pump();
    expect(find.byType(TextField), findsNothing);
    expect(find.text('Remember key in secure storage'), findsNothing);
    expect(search.configuredKey, testKey);
    await tester.tap(find.text('Allow online search'));
    await tester.pump();
    expect(field().controller!.text, replacement);
    expect(field().obscureText, true);
    await tester.tap(find.text('Save search key'));
    await tester.pumpAndSettle();
    expect(field().controller!.text, replacement);
    expect(field().obscureText, true);
    await tester.tap(find.byTooltip('Show search key'));
    await tester.pump();
    expect(field().obscureText, false);
    await tester.pumpWidget(const SizedBox());
    await tester.pumpWidget(settings());
    await tester.pumpAndSettle();
    expect(field().controller!.text, replacement);
    expect(field().obscureText, true);
    await tester.tap(find.text('Forget search key'));
    await tester.pumpAndSettle();
    expect(field().controller!.text, isEmpty);
    expect(search.configured, false);
  });
  testWidgets('SearXNG selection hides key controls and validates URL', (
    tester,
  ) async {
    final search = WebSearchController()..setEnabled(true);
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: SearchSettings(search: search, onChanged: () {}),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.byType(DropdownButtonFormField<SearchProvider>));
    await tester.pumpAndSettle();
    await tester.tap(find.text('SearXNG (free, no key)').last);
    await tester.pumpAndSettle();
    expect(search.configured, true);
    expect(find.text('Save search key'), findsNothing);
    expect(find.byTooltip('Show search key'), findsNothing);
    expect(
      tester.widget<TextField>(find.byType(TextField)).controller!.text,
      defaultSearxngEndpoint,
    );
    await tester.enterText(find.byType(TextField), 'file:///tmp/search');
    await tester.ensureVisible(find.text('Save search URL'));
    await tester.tap(find.text('Save search URL'));
    await tester.pump();
    expect(search.searxngEndpoint, defaultSearxngEndpoint);
    expect(find.textContaining('Enter an HTTP or HTTPS'), findsOneWidget);
    await tester.enterText(
      find.byType(TextField),
      'https://search.example/search?engines=wikipedia',
    );
    await tester.tap(find.text('Save search URL'));
    await tester.pump();
    expect(
      search.searxngEndpoint,
      'https://search.example/search?engines=wikipedia',
    );
  });
  test(
    'SearXNG query encoding, no credentials, normalization and opt-in',
    () async {
      int calls = 0;
      final s = WebSearchController(
        clientFactory: () => MockClient((request) async {
          calls++;
          expect(request.method, 'GET');
          expect(request.url.path, '/search/search');
          expect(request.url.queryParameters, {
            'engines': 'wikipedia',
            'q': 'dansk & English?',
            'format': 'json',
          });
          expect(request.headers.containsKey('authorization'), false);
          expect(request.body, isEmpty);
          expect(request.followRedirects, false);
          return http.Response(
            jsonEncode({
              'results': [
                {'title': 'Bad', 'url': 'javascript:alert(1)'},
                {
                  'title': 'DFM',
                  'url': 'https://example.com',
                  'content': 'Research',
                },
                {'title': 'No snippet', 'url': 'https://example.com/2'},
              ],
            }),
            200,
          );
        }),
      );
      await s.setKey(testKey, remember: false);
      s.configureProvider(
        SearchProvider.searxng,
        '$defaultSearxngEndpoint?engines=wikipedia',
      );
      await expectLater(s.search('dansk & English?'), throwsStateError);
      expect(calls, 0);
      s.setEnabled(true);
      final results = await s.search('dansk & English?');
      expect(results.length, 2);
      expect(results.first['description'], 'Research');
      expect(results.last['description'], '');
      final restored = WebSearchController()
        ..restoreSettings({
          'searchProvider': s.provider.name,
          'searxngEndpoint': s.searxngEndpoint,
        });
      expect(restored.provider, SearchProvider.searxng);
      expect(restored.searxngEndpoint, s.searxngEndpoint);
      expect(restored.configured, true);
      expect(restored.enabled, false);
      restored.restoreSettings({'searxngEndpoint': 'file:///bad'});
      expect(restored.provider, SearchProvider.searxng);
      expect(restored.searxngEndpoint, defaultSearxngEndpoint);
    },
  );
  test(
    'SearXNG malformed, forbidden, oversized and redirected responses fail',
    () async {
      for (final response in [
        http.Response('denied', 403),
        http.Response('', 302, headers: {'location': 'https://example.com'}),
        http.Response('not json', 200),
        http.Response('{}', 200),
        http.Response('x' * 1048577, 200),
      ]) {
        final s = WebSearchController(
          clientFactory: () => MockClient((_) async => response),
        );
        s.configureProvider(SearchProvider.searxng, defaultSearxngEndpoint);
        s.setEnabled(true);
        await expectLater(s.search('test'), throwsStateError);
        expect(s.busy, false);
      }
    },
  );
  test('provider changes cancel pending SearXNG requests', () async {
    final client = PendingClient();
    final search = WebSearchController(clientFactory: () => client);
    search.configureProvider(SearchProvider.searxng, defaultSearxngEndpoint);
    search.setEnabled(true);
    final pending = search.search('test');
    final check = expectLater(pending, throwsStateError);
    search.configureProvider(SearchProvider.mimir, defaultSearxngEndpoint);
    await check;
    await client.aborted.future;
    expect(search.busy, false);
    expect(search.provider, SearchProvider.mimir);
  });
  test(
    'provider and URL survive app archive reopening without saving the key',
    () async {
      final directory = await Directory.systemTemp.createTemp(
        'mimir-search-settings',
      );
      addTearDown(() => directory.delete(recursive: true));
      final store = ChatStore(
        engine: FakeEngine(),
        directory: directory,
        manualStartup: true,
      );
      await store.initialize();
      await store.search.setKey(testKey, remember: false);
      store.search.configureProvider(
        SearchProvider.searxng,
        'https://example.com/search?engines=wikipedia',
      );
      store.search.setEnabled(true);
      store.search.setPageReadingEnabled(true);
      await store.save();
      final archive = File('${directory.path}/conversations.json')
          .readAsStringSync();
      expect(archive, isNot(contains(testKey)));
      final reopened = ChatStore(
        engine: FakeEngine(),
        directory: directory,
        manualStartup: true,
      );
      await reopened.initialize();
      expect(reopened.search.provider, SearchProvider.searxng);
      expect(
        reopened.search.searxngEndpoint,
        'https://example.com/search?engines=wikipedia',
      );
      expect(reopened.search.enabled, true);
      expect(reopened.search.pageReadingEnabled, true);
      expect(reopened.search.configuredKey, isEmpty);
      await store.shutdown();
      await reopened.shutdown();
    },
  );
  testWidgets(
    'page reading is independent, off by default, and removable from tools',
    (tester) async {
      final search = WebSearchController();
      final store = ChatStore(
        engine: FakeEngine(),
        search: search,
        manualStartup: true,
      );
      expect(store.availableWebTools, isEmpty);
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(
              child: SearchSettings(search: search, onChanged: () {}),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('Allow web page reading'));
      await tester.pump();
      expect(search.pageReadingEnabled, true);
      expect(search.enabled, false);
      expect(
        (store.availableWebTools.single['function'] as Map)['name'],
        'read_url',
      );
      await tester.tap(find.text('Allow web page reading'));
      await tester.pump();
      expect(store.availableWebTools, isEmpty);
      await expectLater(
        search.readPage('https://example.org'),
        throwsStateError,
      );
    },
  );
  test('stock prompt upgrades but custom prompts survive', () {
    final data = jsonDecode(
      File('assets/profile.json').readAsStringSync(),
    ) as Map<String, dynamic>;
    expect(data['systemPrompt'], ModelProfile.defaultSystemPrompt);
    data['systemPrompt'] = ModelProfile.defaultSystemPrompt.replaceFirst(
      ' for Danish and English',
      '',
    );
    expect(
      ModelProfile(data).data['systemPrompt'],
      ModelProfile.defaultSystemPrompt,
    );
    data['systemPrompt'] = ModelProfile.defaultSystemPrompt
        .replaceFirst(' for Danish and English', '')
        .replaceFirst('research collaboration', 'collaboration');
    expect(
      ModelProfile(data).data['systemPrompt'],
      contains('research collaboration'),
    );
    data['systemPrompt'] = 'Custom research assistant';
    expect(
      ModelProfile(data).data['systemPrompt'],
      'Custom research assistant',
    );
  });
  test('key is separate, can be session-only, remembered, forgotten', () async {
    final s = WebSearchController()
      ..configureProvider(SearchProvider.mimir, defaultSearxngEndpoint);
    expect(s.enabled, false);
    await s.setKey(testKey, remember: false);
    final other = WebSearchController()
      ..configureProvider(SearchProvider.mimir, defaultSearxngEndpoint);
    await other.load();
    expect(other.configured, false);
    expect(s.configured, true);
    await s.setKey(testKey, remember: true);
    final reloaded = WebSearchController()
      ..configureProvider(SearchProvider.mimir, defaultSearxngEndpoint);
    await reloaded.load();
    expect(reloaded.configured, true);
    await s.setKey('', remember: false);
    final forgotten = WebSearchController()
      ..configureProvider(SearchProvider.mimir, defaultSearxngEndpoint);
    await forgotten.load();
    expect(forgotten.configured, false);
    await expectLater(
      s.setKey('jina_wrong', remember: true),
      throwsFormatException,
    );
  });
  test('network requires opt-in, query only, auth header, no redirects; disable cancels', () async {
    final old = HttpOverrides.current;
    HttpOverrides.global = null;
    addTearDown(() => HttpOverrides.global = old);
    final server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    addTearDown(() => server.close(force: true));
    int calls = 0, status = 200;
    bool slow = false;
    final started = Completer<void>();
    server.listen((request) async {
      calls++;
      expect(request.headers.value('authorization'), 'Bearer $testKey');
      expect(jsonDecode(await utf8.decoder.bind(request).join()), {
        'query': 'Danish models',
      });
      if (slow) {
        started.complete();
        return;
      }
      request.response.statusCode = status;
      request.response.headers.set('location', 'https://example.com/');
      request.response.write(
        jsonEncode({
          'results': [
            {
              'title': 'DFM',
              'url': 'https://example.com',
              'description': 'Research',
            },
          ],
        }),
      );
      await request.response.close();
    });
    final s = WebSearchController(
      endpoint: Uri.parse('http://127.0.0.1:${server.port}'),
      clientFactory: IOClient.new,
    )..configureProvider(SearchProvider.mimir, defaultSearxngEndpoint);
    await s.setKey(testKey, remember: false);
    await expectLater(s.search('Danish models'), throwsStateError);
    expect(calls, 0);
    s.setEnabled(true);
    expect((await s.search('Danish models')).single['title'], 'DFM');
    for (final code in [401, 429, 503, 302]) {
      status = code;
      await expectLater(s.search('Danish models'), throwsStateError);
    }
    expect(calls, 5);
    status = 200;
    slow = true;
    final request = s.search('Danish models');
    final check = expectLater(request, throwsStateError);
    await started.future;
    s.setEnabled(false);
    await check;
    expect(s.busy, false);
  });
}
