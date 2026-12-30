# Threat checklist for a new project

Fifteen questions, asked before building and again before the first release. Written for projects where AI agents do
part of the work. Answer each with one line: **yes, and here is where to see it** / **no, and who fixes it by when** /
**does not apply, because**. "We are careful" is not an answer. An answer nobody can look up counts as no.

**Text and actions**
1. Which text do we read that a stranger could have written (pages, files, comments, logs, tool descriptions), and what is
   the worst action the reader of that text could take?
2. Can the one who reads strangers' text be kept apart from the one who may send, publish, delete or pay?

**Approval**
3. When a person says yes, is it clear to exactly what: which action, which version, which recipient, how much, until when?
4. What happens to that yes when a detail changes, time passes, or the person takes it back?
5. After a long break, a handover or a shortened history: where do we look up the person's own words, not somebody's
   memory of them?

**Access**
6. Does each person, agent and program hold only the access its job needs, and does reading come without writing?
7. If one key is stolen or withdrawn today: what opens, what stops, and how long does replacing it take?
8. Can we tell afterwards who did what?

**Trust and proof**
9. For every "done", "tested" and "approved": what evidence can somebody else open, and is it about this exact version?
10. Is there a check that the one being checked cannot skip or edit?

**When something goes wrong**
11. If an action gives no answer: how do we find out whether it happened before anyone tries again?
12. How do we stop everything at once, and how do we go back to the last good version? Have we tried both?

**Data and the site**
13. Which private data could end up somewhere public (code, history, logs, pictures, addresses, outside services), and what
    refuses it before it leaves?
14. Does the server check, for each request, who is asking and whether this person may do this to this item? Is what one
    person writes shown to others as plain text only, and can another site make a signed-in browser act?

**Things we did not write**
15. For every package, tool and service: which version did we look at, who can change it, and when do we look again?

**Then:** take the three worst answers. For each, name the smallest correction, who does it, and what would show that it
works. Try to prove each protection wrong once: how would you get around it?
