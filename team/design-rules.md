# Design rules

Every screen passes these rules before it ships (from rule 19 on: every new or changed one).

- The **designer** reads them before each task.
- The **tester** checks each one, yes or no, against screenshots at phone and desktop widths.

Source: the ideas of rules 1 to 10 come from part 1 of the video series "How to unslop your UI" by Gokhan Kurt, as
described in an article by JP Caparas (https://news.sulat.com/2026/12/26/unslop-your-ui/, 26 December
2026). The words here are ours. Rules 11 to 18 come from a summary of parts 2 and 3 and are **not yet
verified against the original**. The topics of rules 19 to 30 come from Vercel's Web Interface Guidelines
(https://github.com/vercel-labs/web-interface-guidelines, MIT); the words are ours, and nothing of theirs is installed.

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

## Forms, waiting and finding the way

For new screens, and for a screen when it is changed. The screens from before 2026-12-31 were not checked against these.

19. **Every field has a label that stays.** An example inside the field is an extra and never the label.
20. **A field helps to fill it:** the right keyboard on a phone, the device's own suggestions and password store, and pasting always works.
21. **Enter sends a form of single lines.** In a field for long text it begins a new line.
22. **A mistake is told beside its field,** with how to correct it. The focus goes to the first one, and nothing that was typed is lost.
23. **The button that sends is not greyed out while something is missing:** pressed, it shows what is missing (22). While it sends, it says so, keeps its word, and does not send twice.
24. **What cannot be undone is asked first, by its name** ("Delete the invoice of May?"). Where it can be undone, "Undo" is better than a question.
25. **Work that is not saved is not lost without a word** when somebody leaves the page.
26. **Back leads to the same place:** the same filter, and the list where it stood.
27. **What leads somewhere is a link, what does something is a button.** A link can be opened in a new tab and copied.
28. **A very short wait shows nothing.** A sign of waiting that does appear stays long enough not to flicker.
29. **Dates, numbers and money are written as the visitor's language does.** Digits that stand under each other have one width.
30. **Every screen is drawn four times:** with nothing, with one, with very many, and with very long words.

## At the end of every screen

- The designer lists what was removed and what was kept on purpose.
- The tester confirms full keyboard access: every control can be reached and used, and focus is
  always visible.

Where an outside design tool disagrees with these rules, these rules win.
