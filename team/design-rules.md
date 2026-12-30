# Design rules

Every screen passes these rules before it ships.

- The **designer** reads them before each task.
- The **tester** checks each one, yes or no, against screenshots at phone and desktop widths.

Source: the ideas of rules 1 to 10 come from part 1 of the video series "How to unslop your UI" by Gokhan Kurt, as
described in an article by JP Caparas (https://news.sulat.com/2026/12/26/unslop-your-ui/, 26 December
2026). The words here are ours. Rules 11 to 18 come from a summary of parts 2 and 3 and are **not yet
verified against the original**.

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

1. **Cards and rows have no coloured stripe** along their side. Where a colour means something, words
   say the same thing.
2. **Text that helps nobody is left out:** introductions, a note that says the label again, a note that
   says what a button does. What stays: prices, limits, deadlines, formats and consequences.
3. **From inside a dialog no other dialog opens.** The smaller step is done in place.
4. **A label is a name:** of the thing, or of the action. No slogans, no cheering, no emoji.
5. **When a screen is finished, go over it once more and take things out:** welcome banners, cards of
   statistics and filter pills that nobody needs. A number or a rating is never made up.
6. **What is normal has no badge**, only plain text with its date. A badge is for what needs attention.
7. **The page holds still while it loads.** Images state their width and height, and what comes later
   has its space kept.
8. **A row can be pressed anywhere.** It holds one real link, stretched over all of it, with visible
   focus; the row itself has no click handler.
9. **Before a common screen is designed**, look at how three established products build the same one.
10. **While something loads there is a single skeleton**, in the shape of what is coming, and it is
    replaced once.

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
