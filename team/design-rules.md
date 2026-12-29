# Design rules

Every screen passes these rules before it ships.

- The **designer** reads them before each task.
- The **tester** checks each one, yes or no, against screenshots at phone and desktop widths.

Source: the series "How to unslop your UI" by gokhan. Rules 1 to 10 follow part 1 as summarised at
https://news.sulat.com/2026/12/26/unslop-your-ui/ (26 December 2026). Rules 11 to 18 come from a
summary of parts 2 and 3 and are **not yet verified against the original**.

## How a design starts

Every visual design starts from a concept image made with an image model. Small fixes need no image.

1. The **designer** writes the request for the image.
2. The **manager** has the image made with the operator's image tool. An example is Gemini, through the
   operator's own browser and subscription; any image model can take its place. If the tool is not
   reachable, the manager tells the operator.
3. The **operator** can ask for changes before anything is built.
4. The **designer** turns the image into a spec.
5. The **tester** compares the built result with the image and with the design rules below.

Limits:

- The image never overrides the rules on accessibility, legibility or performance, or the design rules
  below.
- No private data, no real board data and no screenshot of it goes into a request.
- No brand or existing character is imitated.
- The image itself stays out of the repository.

## From part 1

1. **No coloured stripe** down the side of a card or row. A colour that carries meaning is also
   stated in words.
2. **No needless helper text.** No intros, no note that repeats a label, no note that describes a
   button. Keep only prices, limits, deadlines, formats and consequences.
3. **A dialog never opens a dialog.** Do the smaller step inline.
4. **Plain labels.** The name of the thing and the name of the action. No slogans, cheering or emoji.
5. **A second pass that deletes more.** No welcome banner, stat cards or filter pills that are not
   needed. No invented number or rating.
6. **Badges only for exceptions.** The normal state is plain text with its date. Only what needs
   attention gets a badge.
7. **Nothing jumps on load.** Every image has a width and a height. Space is reserved for content
   that arrives late.
8. **The whole row opens the item.** One real link per row, stretched over the row, with visible
   focus. No click handler on the row.
9. **Study three established products** that build the same common screen before designing it.
10. **One loading skeleton**, shaped like the content, swapped once.

## From parts 2 and 3 (not yet verified against the original)

11. No purple gradients, glowing borders, pulsing "live" dots, sparkle icons or emoji used as icons.
12. No border inside a border.
13. No fake photos, invented numbers or AI-sounding copy.
14. Colour and badges only for meaning: an exception, a state, or the one primary action.
15. Controls sit next to what they change. Groups are separated by space. One primary action per view.
16. Long lists are capped, with "show more".
17. Filters and tabs live in the URL.
18. Nothing moves on hover.

## At the end of every screen

- The designer lists what was removed and what was kept on purpose.
- The tester confirms full keyboard access: every control can be reached and used, and focus is
  always visible.

Where an outside design tool disagrees with these rules, these rules win.
