import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:url_launcher/url_launcher.dart';

import 'web_page.dart';

Future<void> showWebLink(BuildContext context, String href) async {
  Uri? uri;
  try {
    uri = webUri(href);
  } on FormatException {
    /* Copy-only for non-web URIs. */
  }
  await showDialog<void>(
    context: context,
    builder: (context) => AlertDialog(
      title: const Text('Link'),
      content: SelectableText(href),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Close'),
        ),
        TextButton(
          onPressed: () async {
            await Clipboard.setData(ClipboardData(text: href));
            if (context.mounted) Navigator.pop(context);
          },
          child: const Text('Copy link'),
        ),
        if (uri != null)
          FilledButton(
            onPressed: () async {
              bool opened = false;
              try {
                opened = await launchUrl(
                  uri!,
                  mode: LaunchMode.externalApplication,
                );
              } catch (_) {
                /* Show an actionable failure. */
              }
              if (!context.mounted) return;
              if (opened) {
                Navigator.pop(context);
              } else {
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(
                    content: Text(
                      'Could not open the browser. You can copy the link instead.',
                    ),
                  ),
                );
              }
            },
            child: const Text('Open in browser'),
          ),
      ],
    ),
  );
}

/// User messages stay literal, with only explicit HTTP(S) addresses clickable.
class LiteralLinkText extends StatefulWidget {
  final String text;
  final TextStyle? style;
  const LiteralLinkText(this.text, {super.key, this.style});
  @override
  State<LiteralLinkText> createState() => _LiteralLinkTextState();
}

class _LiteralLinkTextState extends State<LiteralLinkText> {
  final recognizers = <TapGestureRecognizer>[];
  void clear() {
    for (final r in recognizers) {
      r.dispose();
    }
    recognizers.clear();
  }

  @override
  void dispose() {
    clear();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    clear();
    final spans = <TextSpan>[];
    var offset = 0;
    for (final match in RegExp(r'https?://[^\s<>]+').allMatches(widget.text)) {
      var link = match.group(0)!.replaceFirst(RegExp(r'[.,;!?)\]]+$'), '');
      if (link.isEmpty) continue;
      spans.add(TextSpan(text: widget.text.substring(offset, match.start)));
      final tap = TapGestureRecognizer()
        ..onTap = () => showWebLink(context, link);
      recognizers.add(tap);
      spans.add(
        TextSpan(
          text: link,
          recognizer: tap,
          style: TextStyle(
            color: Theme.of(context).colorScheme.primary,
            decoration: TextDecoration.underline,
          ),
        ),
      );
      offset = match.start + link.length;
    }
    spans.add(TextSpan(text: widget.text.substring(offset)));
    return SelectableText.rich(TextSpan(children: spans), style: widget.style);
  }
}
