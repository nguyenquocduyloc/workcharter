---
format_version: 1
title: Offline exhibition catalog
status: confirmed
---

## Resume
- Phase: Implementation, round 2
- Next action: Build the print proof for the catalog.
- Blocker: Q07 needs the credit-line treatment for unsigned works.

## Decisions
- D01 Ship a static catalog — The exhibition floor has intermittent network access.
- D02 Use local image assets — A closed venue network must still show previews.
- D03 Group entries by gallery — Visitors navigate the building by gallery number.
- D04 Sort by wall order within each gallery — The catalog should follow the walking route.
- D05 Keep published entry ids stable — Printed labels refer to the same ids.
- D06 Use descriptive alt text — The catalog must support screen readers.
- D07 Label unavailable images — A missing preview must still leave a legible entry.
- D08 Use a text index for search — Small collections can be searched offline.
- D09 Print a single column — Captions need enough room on narrow sheets.
- D10 Exclude unpublished drafts — Gallery staff rehearse with unfinished records.
- D11 Keep the source catalog UTF-8 — Original spellings belong in published captions.
- D12 Publish a separate credit line — Visitors scan captions and attribution separately.

## Cases
- C01 An image file is absent — Show the entry with its unavailable image label.
- C02 A gallery has no published entries — Keep the gallery number and show an empty section.

## Answers

### Q01 Which spelling should appear in captions?
~~~~text
Keep “Nhà triển lãm” as written.
  Use the `label | caption` field for the printed card. 🖼️

~~~~

### Q02 What is the visitor route?
~~~~text
"Hall B" follows the vestibule.
Use `east | west` when the sign says "Lối đi". 🚪
~~~~

### Q03 How should placeholders read?
~~~~text
Say "Hình chưa có" on the card.
  Preserve the `missing | pending` distinction. 🗂️

~~~~

### Q04 How should we show edition notes?
~~~~text
Use "Ấn bản" before the edition number.
This label stays literal:
```
`single` | `series` 🎨
```

~~~~

### Q05 What should appear in the footer?
~~~~text
Print "Danh mục" on every page.
Then add a tab:	`room | page` 📄


~~~~

### Q06 Where do accessibility notes go?
~~~~text
Use the "Ghi chú" panel.
Put `audio | text` on its own line. 🔊
~~~~

## Open questions
- Q07 How should the credit line read for unsigned works?
- Q08 Should large type use a separate print layout?
- Q09 Which gallery map revision should ship?

## Todo
- [x] 10% T01 Export source records — evidence: E-101 accepted source export
- [x] 15% T02 Validate gallery ordering — evidence: E-102 approved route sample
- [ ] 12% T03 Build the offline search index — evidence: —
- [ ] 18% T04 Verify the image fallback — evidence: —
- [ ] 8% T05 Build the print proof — evidence: —
- [ ] 14% T06 Review the accessibility notes — evidence: —
- [ ] 16% T07 Verify the gallery map — evidence: —
- [ ] 7% T08 Package the catalog — evidence: —

## In flight
- #318 Render gallery groups — review
- #321 Render long captions — draft
