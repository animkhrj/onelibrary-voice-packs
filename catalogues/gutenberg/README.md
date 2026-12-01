# OneLibrary Gutenberg catalogue fallback

Public Gutenberg metadata, hosted separately from the existing Kokoro assets.

The snapshot contains 78,518 text editions from the official Gutenberg CSV via its PGLAF mirror, retrieved on 1 December 2026. It contains no book files or cover images.

Online search remains first. On failure, OneLibrary downloads and validates this catalogue once, then searches its local cache. Updates are checked only on explicit Read refresh after installation. Live popularity counts are not included; fallback ordering is labelled.

Publish versioned ZIP archives first and update manifest.json last. Preserve prior archive versions.
