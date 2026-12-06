# Final PDF visual QA record

Complete this file only after compiling and rendering the final PDF. Use actual page numbers and inspect the rendered pixels, not only the source.

```text
pdf: paper/main.pdf
pdf_sha256: <hex digest of the inspected PDF>
render_dir: paper/qa/rendered
total_pages: <integer>
body_reference_pages: <integer>
appendix_start_page: <integer>
first_page_fill: <nearly-full/pass/fail with note>
flowchart_pages_inspected: <comma-separated page numbers>
edge_crossings: 0
text_overlaps: 0
clipped_objects: 0
table_overflows: 0
code_listing_legibility: <pass/fail with note>
representative_appendix_pages_inspected: <page numbers>
every_page_thumbnail_scan: <pass/fail>
reviewer: <human or agent role>
timestamp: <ISO-8601>
```

Store exactly one `page-<number>.png` or `.jpg` per PDF page in the render directory, numbered consecutively from 1 through the PDF page count. Record the final PDF SHA-256. The record and every rendered page must postdate the final PDF. Any nonzero crossing, overlap, clipping, or overflow reopens paper editing and compilation. Record the corrected PDF, not a superseded build.
