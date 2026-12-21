import 'dart:convert';

import 'package:html/parser.dart' as html;
import 'package:html/dom.dart' as dom;
import 'package:punycoder/punycoder.dart';

import 'network.dart';

/// Canonical web URL shared by page reading and deliberate browser opening.
Uri webUri(String value) {
  final uri = Uri.parse(value.trim());
  if (!['http', 'https'].contains(uri.scheme) ||
      uri.host.isEmpty ||
      uri.userInfo.isNotEmpty ||
      value.length > 4000) {
    throw const FormatException(
      'Use an HTTP or HTTPS URL without credentials.',
    );
  }
  return uri.replace(host: domainToAscii(Uri.decodeComponent(uri.host)));
}

/// Fetch text only: no scripts, subresources, cookies or authentication.
Future<Map<String, Object>> readWebPage(
  NetworkSession session,
  String url,
) async {
  var uri = webUri(url);
  for (var hop = 0; hop <= 3; hop++) {
    final response = await session.send(
      'GET',
      uri,
      headers: {'accept': 'text/html, text/plain;q=0.9'},
    );
    if ([301, 302, 303, 307, 308].contains(response.statusCode)) {
      await response.stream.listen((_) {}).cancel();
      final location = response.headers['location'];
      if (hop == 3 || location == null) {
        throw StateError('Too many page redirects.');
      }
      final next = webUri(uri.resolve(location).toString());
      if (uri.scheme == 'https' && next.scheme != 'https') {
        throw StateError('Refusing an insecure page redirect.');
      }
      uri = next;
      continue;
    }
    if (response.statusCode != 200) {
      throw StateError('Page returned HTTP ${response.statusCode}.');
    }
    final contentType = response.headers['content-type'] ?? '';
    if (!contentType.startsWith('text/html') &&
        !contentType.startsWith('text/plain') &&
        !contentType.startsWith('application/xhtml+xml')) {
      throw StateError('This tool reads HTML and plain text pages only.');
    }
    final bytes = <int>[];
    await for (final chunk in response.stream) {
      if (bytes.length + chunk.length > 1048576) {
        throw StateError('Page is too large.');
      }
      bytes.addAll(chunk);
    }
    final source = contentType.toLowerCase().contains('charset=iso-8859-1')
        ? latin1.decode(bytes)
        : utf8.decode(bytes, allowMalformed: true);
    String title = '', text;
    if (contentType.startsWith('text/plain')) {
      text = source;
    } else {
      final document = html.parse(source);
      title = document.querySelector('title')?.text.trim() ?? '';
      for (final element in document.querySelectorAll(
        'script, style, noscript, template, svg, nav, header, footer, [hidden], [aria-hidden="true"]',
      )) {
        element.remove();
      }
      final body =
          document.querySelector('main') ??
          document.querySelector('article') ??
          document.body;
      for (final element
          in body?.querySelectorAll(
                'p, div, section, li, h1, h2, h3, h4, tr, br',
              ) ??
              <dom.Element>[]) {
        element.nodes.add(dom.Text('\n'));
      }
      text = body?.text ?? '';
    }
    text = text
        .replaceAll(RegExp(r'[^\S\n]+'), ' ')
        .replaceAll(RegExp(r' *\n *'), '\n')
        .replaceAll(RegExp(r'\n{3,}'), '\n\n')
        .trim();
    if (text.isEmpty) {
      throw StateError(
        'No readable page text. This site may require JavaScript.',
      );
    }
    const limit = 10000;
    return {
      'url': uri.toString(),
      'title': title.length > 500 ? title.substring(0, 500) : title,
      'text': text.length > limit ? text.substring(0, limit) : text,
      'truncated': text.length > limit,
    };
  }
  throw StateError('Could not read page.');
}
