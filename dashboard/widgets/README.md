# Widgets

## SUMMARY
Widgets are drop-in folders. In the adopter edition every page, Home included, is a page of widgets: you pick them at first sign-in and change them any time under Settings, Widgets. Run `python3 ../server.py --catalog` after adding a widget. Every widget follows the summary first rule below.

## FORMAT
Each widget is a folder under `widgets/` with `widget.json` (its id, title and the data it reads), `widget.js` (how it draws) and `widget.css`. Copy an existing widget, such as `widgets/ad-home`, as a starting point.

## DESIGN RULE: SUMMARY FIRST, NO LONG LISTS
No widget shows a long list or table in its default view. Lead with counts and with anything failing, held, blocked, stale or waiting on you. Group the rest (by lane, status, owner, schedule) as chips. Put full rows behind a click in the shared details panel (ctx.detail, data-dt, data-card, data-job, data-queue).
Every top menu opens on a Summary tab that shows all of its sections at once, with Home as the model. A widget used on a Summary tab gets ctx.compact and renders its shortest form. A history lane (Done) shows counts and a trend, never its rows.
Check a new or changed widget against this rule before you use it.
