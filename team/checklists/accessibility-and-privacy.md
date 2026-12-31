# Accessibility and privacy checklist

For the `accessibility-and-privacy` role, on every change to something a visitor sees, sends or leaves
behind. Aim: WCAG 2.2 AA, plus the local standard the project names (in Israel: Standard 5568).

- **Block** = the change does not ship until it is fixed. **Report** = a finding with an owner and a date.
- Answer each line yes, no or "does not apply" with the reason. **A check that was skipped, or a tool
  that was missing, is written "not run". It is never a pass.**
- Run it in two engines (one WebKit), in every language, light and dark, at 320, 390 and 1280 px.
- A developer turns every "no" into a test that fails before the fix (rule 17).

## Accessibility

| # | Check | How | If not |
|---|---|---|---|
| A1 | Every control is reached and used by keyboard, in reading order, and nothing traps the focus. The browser's and the screen reader's own keys keep working. | Tab forward and back through each page and open sheet; Enter, Space, Escape. | Block |
| A2 | The focus is always visible, and the focused item is never wholly under a sticky bar or sheet. | At each stop compare its box with every sticky or fixed box; look at a screenshot. Use long lists. | Block |
| A3 | Opening a sheet puts the focus on its title, not in a text box; closing gives it back to what opened it; the page behind neither scrolls nor takes focus. | Open and close each by keyboard and by touch. | Block |
| A4 | Every control has a name and the right role and state. A toggle changes its label or its pressed state, not both. | Read the browser's accessibility tree, not only the HTML. | Block |
| A5 | News and errors (connection lost, access ended, late) are announced once and politely; a refresh with no news says nothing. | Cut the server, answer 401, change one record; read the live region. Repeat with a sheet open. | Block |
| A6 | Text contrast is 4.5:1, large text and control edges 3:1. Text drawn on a canvas counts. | Compute it for every visible text in both colour schemes; for a canvas, from the colours it is drawn with. | Block |
| A7 | No meaning is carried by colour alone. | Every state also has a word or a shape. | Block |
| A8 | Targets are at least 24 x 24 px, main controls 44 x 44. | Measure every control. | Block under 24, report under 44 |
| A9 | At 320 px, with text at 200%, and with WCAG text spacing: no sideways scroll, nothing cut, nothing covered. | Measure overflow and clipped boxes, with long real-length texts, and look at the screenshots. | Block |
| A10 | Shortened text can be opened in full on the same page. | Use a text twice as long as the sample data. | Block |
| A11 | Everything done by dragging, pinching or a joystick can also be done by single taps and by keyboard. | List the gestures and try the other way for each. | Block if information or a task is lost, otherwise report |
| A12 | With reduced motion nothing glides. Anything that moves or refreshes by itself can be paused. | Emulate the setting; find the pause control by keyboard. | Block |
| A13 | A 3D, canvas or map view has a plain-page equal: the same facts and actions, with no 3D available too. | Compare field by field; switch WebGL off. | Block |
| A14 | The way to that plain page comes before the scene in keyboard order. | First Tab on the page. | Report |
| A15 | Page language, direction and title are right on every page, error and sign-in pages included; an error says what to do next. | Open each error page in each language. | Report |
| A16 | An automated scanner (such as axe-core) finds 0 WCAG A and AA violations. | Run it on every page and open sheet, if it is approved and installed. | Block on a violation; "not run" if missing |
| A17 | A person has used the main journey with a real screen reader and a real phone. | Record who, which reader, which device, when. | "Not checked": rule 16 |
| A18 | In Windows high contrast (forced colours) every text, control, focus mark, state and icon is still seen, and a canvas has its plain-page equal. | Emulate forced colours in an engine that supports it, with a dark and a light theme, on every page and open sheet; look at the screenshots. Record whether it was also seen on a real Windows machine. | Block; seen only by emulation is written so |
| A19 | With the browser's own zoom at 200% and 400%, everything can be read and used, with no sideways scroll except where the content needs two dimensions. | Zoom the browser itself, on a desktop window 1280 px wide, on every page and open sheet. Larger text or a narrow window is not the same check. | Block; "not run" if only imitated |
| A20 | Nothing flashes more than three times in a second (WCAG 2.3.1), also not when a key or a button is held down. | Hold each one that changes a large part of the picture; count the flashes in a second. As WCAG 2.3.1 defines it: a flash is a change of at least 0.1 in relative luminance and back, where the darker state is below 0.8, together over a quarter of any 341 x 256 px. A pair of opposing changes to or from a saturated red counts as a flash too, also when the brightness hardly changes. More than three in a second is a no (after WCAG 2.2 of the W3C, success criterion 2.3.1 and its glossary, in our words). In doubt, a recorded clip goes through a recognised flash analysis tool. | Block |

## The accessibility menu (rule 20)

The menu is an addition. Do lines A1 to A20 first, **with the menu untouched**: a "no" there is not
repaired by an option in the menu.

| # | Check | How | If not |
|---|---|---|---|
| M1 | The site has the menu, on every page people use, error and sign-in pages included. | Open every page in every language. | Block. A site from before the rule gets it in its next version; until then the report says "no menu yet" |
| M2 | It offers at least text size, contrast, spacing and stopping motion. | Read the list of options. | Block |
| M3 | The menu itself passes A1 to A9: reached early by keyboard, named, with its state read out, and usable by touch at 320 px. | Run those lines on the open menu. | Block |
| M4 | Every option does what its name says on every screen, on a canvas too or on its plain-page equal. | Each option alone, on every page and open sheet, in every language, on phone and desktop: compare before and after. | Block |
| M5 | No option breaks a screen: nothing cut, covered or unreadable, and no control lost. | In the same runs, repeat A6, A8 and A9. | Block |
| M6 | Options work together. | Every pair of options, and all of them at their strongest, on every page; at 320 px and 1280 px, in every language. Write down which combinations were run. | Block if information or a task is lost, otherwise report |
| M7 | The menu respects the person's own settings: reduced motion, forced colours, text size and zoom keep working with it, and no option undoes them. | Turn on each system setting, then each option. | Block |
| M8 | A choice stays on the next page and the next visit, and one action resets everything. | Choose, move, reload, reset. | Report; block if there is no way back |
| M9 | The menu sends nothing out and tells nobody what was chosen. If the choice is kept, it is kept in the visitor's browser and the privacy page says so. | P1 and P2 with the menu in use. | Block |

## Privacy

| # | Check | How | If not |
|---|---|---|---|
| P1 | Each item collected, stored, logged or sent has a written purpose, and nothing is without one. | List cookies, browser storage, server memory, logs and outside services from the code and from a real run. | Block |
| P2 | No request goes to another host: fonts, scripts, images, analytics. | Record all requests on every page. | Block, unless the operator approved it and the notice names it |
| P3 | Cookies hold no personal data and no raw token; they are HttpOnly, SameSite and Secure, with a stated life. | Read them after every action that sets one. | Block |
| P4 | Logs hold no token, no content of private records and no visitor address beyond what abuse handling needs; how long they are kept is known. | Trigger each log line and read it. Ask the host's settings for the retention. | Block on a token or content, otherwise report |
| P5 | A private page shows nothing before sign-in: page, API, title, error text, source. | Open every address without access and with wrong access. | Block |
| P6 | A public demo runs on made-up data and holds no key. | Read its settings (names only) and its API answer. | Block |
| P7 | The README and the privacy page say exactly what the code does. | Compare them line by line with P1. They change in the same change as the code. | Block |

## A public site also needs

| # | Check | How | If not |
|---|---|---|---|
| S1 | An accessibility statement, linked from every page: standard and level, date and method of the last check, known gaps and the other way round them, and a named contact with a way to reach them. | Open it in every language; an empty or placeholder contact is a "no". | Block, unless the legal advisor recorded that it is not needed |
| S2 | A privacy page: who runs the site, what is collected and why, who receives it, how long it is kept, how to ask about it. | Compare with P1. | Block, unless the legal advisor recorded that it is not needed |
| S3 | The operator supplied the contact and approved its publication. It comes from the environment, never from the repository. | Look for the approval on the card. | Block |

Whether a law applies, an exemption, and the final wording are for a human lawyer, through the legal
advisor. This list gives no legal sign-off.
