import 'package:flutter/material.dart';

import 'search.dart';
import 'settings_widgets.dart';

class SearchSettings extends StatefulWidget {
  final WebSearchController search;
  final VoidCallback onChanged;
  const SearchSettings({
    super.key,
    required this.search,
    required this.onChanged,
  });
  @override
  State<SearchSettings> createState() => _SearchSettingsState();
}

class _SearchSettingsState extends State<SearchSettings> {
  final keyInput = TextEditingController();
  late final urlInput = TextEditingController(
    text: widget.search.searxngEndpoint,
  );
  bool remember = true, saving = false, loading = true, visible = false;
  String? error;
  @override
  void initState() {
    super.initState();
    loadKey();
  }

  Future<void> loadKey() async {
    await widget.search.load();
    if (!mounted) return;
    setState(() {
      keyInput.text = widget.search.configuredKey;
      loading = false;
    });
  }

  @override
  void dispose() {
    keyInput.dispose();
    urlInput.dispose();
    super.dispose();
  }

  Future<void> save(String value) async {
    setState(() {
      saving = true;
      error = null;
    });
    try {
      await widget.search.setKey(value, remember: remember);
      if (!mounted) return;
      keyInput.text = widget.search.configuredKey;
      visible = false;
    } on FormatException catch (e) {
      error = e.message;
    } finally {
      if (mounted) setState(() => saving = false);
    }
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: widget.search,
    builder: (_, _) => Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          title: const Text('Allow web page reading'),
          subtitle: const Text(
            'Off by default. Lets Mimir read HTTP/HTTPS pages directly. Requested URLs go to those websites. No search key is required.',
          ),
          value: widget.search.pageReadingEnabled,
          onChanged: (value) {
            widget.search.setPageReadingEnabled(value);
            widget.onChanged();
          },
        ),
        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          title: const Text('Allow online search'),
          subtitle: const Text(
            'Off by default. Search queries go to your selected provider and its search engines. Queries may include details from your chat.',
          ),
          value: widget.search.enabled,
          onChanged: (v) {
            if (!v) setState(() => visible = false);
            widget.search.setEnabled(v);
            widget.onChanged();
          },
        ),
        if (widget.search.enabled) ...[
          DropdownButtonFormField<SearchProvider>(
            initialValue: widget.search.provider,
            decoration: settingsInput('Search provider'),
            items: const [
              DropdownMenuItem(
                value: SearchProvider.mimir,
                child: Text('Mimir service (mimir_* key)'),
              ),
              DropdownMenuItem(
                value: SearchProvider.searxng,
                child: Text('SearXNG (free, no key)'),
              ),
            ],
            onChanged: loading
                ? null
                : (value) {
                    if (value == null) return;
                    widget.search.configureProvider(
                      value,
                      widget.search.searxngEndpoint,
                    );
                    setState(() {
                      visible = false;
                      error = null;
                    });
                    widget.onChanged();
                  },
          ),
          const SizedBox(height: 12),
          if (widget.search.provider == SearchProvider.searxng) ...[
            TextField(
              controller: urlInput,
              autocorrect: false,
              enableSuggestions: false,
              decoration: settingsInput('SearXNG search URL'),
            ),
            const SettingsHelp(
              'Queries are sent directly to this instance. No Mimir or Jina key is sent. The instance must support JSON results. HTTP sends queries unencrypted; use HTTPS where available.',
            ),
            FilledButton.tonal(
              onPressed: () {
                try {
                  widget.search.configureProvider(
                    SearchProvider.searxng,
                    urlInput.text,
                  );
                  setState(() => error = null);
                  widget.onChanged();
                } on FormatException catch (e) {
                  setState(() => error = e.message);
                }
              },
              child: const Text('Save search URL'),
            ),
          ] else ...[
            const SettingsHelp('Search through the Mimir service and Jina AI.'),
            SettingsValue(
              'Key status',
              widget.search.configured
                  ? 'Search key configured'
                  : 'No search key configured',
            ),
            TextField(
              controller: keyInput,
              obscureText: !visible,
              obscuringCharacter: '*',
              autocorrect: false,
              enableSuggestions: false,
              enabled: !saving && !loading,
              decoration: settingsInput('Search key').copyWith(
                hintText: 'mimir_<hex>',
                suffixIcon: IconButton(
                  tooltip: visible ? 'Hide search key' : 'Show search key',
                  icon: Icon(visible ? Icons.visibility_off : Icons.visibility),
                  onPressed: saving || loading
                      ? null
                      : () => setState(() => visible = !visible),
                ),
              ),
            ),
            CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              title: const Text('Remember key in secure storage'),
              value: remember,
              onChanged: saving ? null : (v) => setState(() => remember = v!),
            ),
            Wrap(
              children: [
                FilledButton.tonal(
                  onPressed: saving || loading
                      ? null
                      : () => save(keyInput.text),
                  child: const Text('Save search key'),
                ),
                TextButton(
                  onPressed: saving || loading ? null : () => save(''),
                  child: const Text('Forget search key'),
                ),
              ],
            ),
          ],
          if (error != null)
            Text(
              error!,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
          if (widget.search.message != null)
            SettingsHelp(widget.search.message!),
        ],
      ],
    ),
  );
}
