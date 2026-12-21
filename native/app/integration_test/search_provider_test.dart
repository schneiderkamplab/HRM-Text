import 'package:dfm_mimir/search.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';

// Explicit live test only; never run as part of the offline unit suite.
void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets('SearXNG live search via platform transport without a key', (
    tester,
  ) async {
    final search = WebSearchController();
    search.configureProvider(SearchProvider.searxng, defaultSearxngEndpoint);
    expect(search.configuredKey, isEmpty);
    await expectLater(
      search.search('Gemma 4 inference performance'),
      throwsStateError,
    );
    search.setEnabled(true);
    final results = await search.search('Gemma 4 inference performance');
    expect(results, isNotEmpty);
    expect(results.length, lessThanOrEqualTo(5));
    expect(results.first['title'], isNotEmpty);
    expect(Uri.parse(results.first['url']!).host, isNotEmpty);
    search.setEnabled(false);
    search.dispose();
  });
  testWidgets('reads the supplied Norwegian summit URL through platform HTTP', (
    tester,
  ) async {
    final search = WebSearchController()..setPageReadingEnabled(true);
    final page = await search.readPage(
      'https://www.språkmodellklynge.no/summit/',
    );
    expect(page['text'], contains('Summit'));
    expect(page['text'], contains('Schneider'));
    expect(page['url'], 'https://www.xn--sprkmodellklynge-fob.no/summit/');
    search.dispose();
  });
}
