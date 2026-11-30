#!/usr/bin/env python3
"""Inventory suspicious driver patterns for manual review; matches are not bugs."""
import collections
import json
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])
patterns = {
    'possible_overlapping_format': re.compile(
        r'\b(?:s[cn]*printf)\s*\(\s*(\w+)\s*,\s*(?:[^,\n]+,\s*)?'
        r'"[^"\n]*%s[^"\n]*"\s*,\s*\1\b'),
    'page_size_after_buffer_offset': re.compile(
        r'\bsnprintf\s*\(\s*\w+\s*\+\s*\w+\s*,\s*PAGE_SIZE\s*,'),
    'destination_size_needs_type_review': re.compile(
        r'\b(?:memset|memcpy|strncpy)\s*\(\s*(\w+)\s*,[^;\n]*'
        r'sizeof\s*\(\s*\1\s*\)'),
}
files = sorted(p for folder in ('drivers', 'sound')
               for p in (root / folder).rglob('*') if p.suffix in ('.c', '.h'))
hits = []
for path in files:
    source = path.read_text(errors='replace')
    for kind, pattern in patterns.items():
        for match in pattern.finditer(source):
            hits.append({'kind': kind, 'path': str(path.relative_to(root)),
                         'line': source.count('\n', 0, match.start()) + 1,
                         'text': match.group(0)})
print(json.dumps({'files_scanned': len(files),
                  'candidate_counts': dict(collections.Counter(h['kind'] for h in hits)),
                  'candidates': hits}, indent=2))
