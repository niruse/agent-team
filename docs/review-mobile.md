# First mobile review (T-039): the release on phones

- Date: 2026-12-29. Reviewer: `mobile-tester`. Commit `d760e95`, demo board, 36 people.
- Engines: Chromium build 1243 and WebKit build 2359 (Playwright 1.63.0). **Emulated phones only; no real phone.** Touch in Chromium goes through the browser's own input. In WebKit taps are real taps of the test browser, but holds, drags and two fingers are made pointer events.

## Verdict

**Yes, with known faults, in both engines.** Nothing found stops the release: nobody gets stuck, every sheet and card can be left, and walking, looking and tapping people work upright and sideways. The lines under "Not checked" still need the operator's explicit decision (rule 16).

## Sizes (CSS px)

| Phone | Upright | Sideways |
|---|---|---|
| iPhone, browser bars shown | 396x690 | 750x295 |
| iPhone, bars hidden | 396x800 | 750x375 |
| Small phone | 320x568 | 568x232 |
| Large Android | 412x785, 412x915 | 915x340, 915x412 |

Ten states of the office were photographed and looked at: from above, the question, sticks, the notice open, settings, the CEO room with the list and without it, a person at a desk, a card in the crowd, the crowd. Both iPhone sizes with bars ran in both engines, the bars-hidden iPhone and the small phone in WebKit only, the large Android in Chromium only. Languages and light or dark were spread over the sizes, not combined with every one. A further 17 sizes from 340 to 915 px wide were measured for buttons under the sticks, in Chromium.

## Findings

"Tonight": belongs to this release and is not known to be covered by the planned look. "New look": the planned CEO wall and the rule for a sideways phone should solve it. None blocks.

**Medium**

- **M1. Sideways, the sticks cover what is to be read. New look.** 750x295 and 750x375, both engines. They lie over name tags, signs and the bubble of people at the sides; in the CEO room the looking stick (Hebrew) or the walking stick (English) covers the first tiles, which are the late and stuck ones. In Hebrew at 750x375 with the list closed the late tile is also cut by the screen's edge.
- **M2. Sideways, opening the notice pushes the language switch under a stick. Tonight.** 750x295 and 750x375, both engines, sticks on: tap "Demo mode". The language switch drops to a second row under a stick and cannot be pressed; at 750x295 the other stick covers part of the notice's text. A second tap on the notice puts it right.
- **M3. On a very low screen the sticks cover the top buttons. New look.** 568x232, WebKit, sticks on: the list link, the language switch and the notice cannot be pressed. The movement button can, and "Tap to walk" frees them. At 667x275 and 734x280 the edges touch, but the middles can be pressed; from 667x300 up nothing overlaps while the notice is closed. A larger page zoom in the phone's browser makes the page smaller in the same way (reasoned, not tried).
- **M4. Turning the phone does not frame the view again. Tonight.** Both engines. From above, sideways to upright: the plan is cut at both sides (its near corners are 1.6 times the half width). In the CEO room, upright to sideways: the buttons cover the top row of tiles; sideways to upright: the wall is far, small and cut. Pressing the view button, or the CEO room button, twice frames it again.

**Low**

- **M5. Sideways, a slow second tap on the CEO room button closes the list. Tonight.** 750x295, both engines, 0.7 s between the taps; at 0.12 and 0.45 s the list stays. Sideways the list is beside the button, so the second tap counts as a tap outside. The visitor stays in the room.
- **M6. Sideways, somebody else's name tag can lie over a person's body. New look.** 750x295, English, both engines: 35 of 36 people open their own card. "Accessibility and privacy" opens "Frontend developer", whose tag is drawn there. This follows section 19 (a tap opens what is seen), but five rows of tags over one person are hard to read. Upright: 36 of 36 (Chromium).
- **M7. At 320 px wide in English, and at 396 px with text at 130%, the words under the sticks lie on "View from above". Tonight.** Both engines for the large text, WebKit for 320 px. The middle of the button works; its ends drive a stick.
- **M8. Sideways, some people in the crowd are visited without a name. New look.** "Integrations specialist", 750x295 (WebKit) and 915x340 (Chromium): no name tag, and at 750x295 the head is behind the top buttons.
- **M9. From above, a tap on a body mostly opens somebody else. New look.** Chromium: sideways 6 of 36 are right, upright 20 of 36, because other people's tags cover the small figures. A tap on a name tag is right every time (12 of 12, 15 of 15).

## What works

- **Sticks:** both together walk and turn; both rest when lifted; no text selected after a hold of 1.8 s on the word under the stick. Both engines, at 396x690, 750x295 and 568x232 (the long hold at 750x295 only).
- **Turning the phone:** with a stick held the walk goes on and stops at the lift. With the list or a card open the sheet takes its new shape and closes. Both engines.
- **Looking:** a drag to the right looks right, a drag down looks down, the looking stick to the right looks right.
- **Touches that slide:** from a stick to a button, and from a button to the scene: nothing is pressed.
- **Tap to walk:** clear floor was reached upright and sideways in both engines. One long walk upright (14 m) was still under way when first measured, and was seen to arrive close to its target in Chromium.
- **The way round:** CEO room, list, a row, its card, close, back, list page: both engines, both directions. A card opened from above closes by a tap outside. Scrolling the list by finger opens nothing (Chromium).
- **The list page and the sign-in page (401):** six sizes, two languages, WebKit: no sideways scroll, nothing cut or covered.
- **Touch targets:** no button, link or setting under 44 px in any state measured.
- **Slow phone and network** (Chromium, processor slowed 4 times, about 1.6 Mbit/s): the office was ready after 5.7 s. A press on the CEO room button before that does nothing.

## Not checked, and the user touches it (rule 16)

1. **A real phone of any kind**: the notch, the home bar, the browser's bars sliding in and out, the edge swipe, two real thumbs, the magnifier.
2. **Real finger drags, pinches and holds in WebKit.** Pinch was not tried here in either engine.
3. **Coming back after the phone was locked, or after a call in mid-hold.**
4. **Turning the phone during a tap walk** (it was turned with a stick held).
5. **The system's own large text and the browser's page zoom**; large text was imitated in the page.
6. **Reduced motion.**
7. **Tapping all 36 people upright in WebKit, and sideways in Hebrew.**
8. **Frame rate, heat and battery.**
