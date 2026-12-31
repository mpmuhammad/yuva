# Yuva League

Registration, draw, live scores and points tables for the Yuva Thiruvallur inter-unit football league.
Built for Frappe v16 with Vue 3 and [Frappe UI](https://ui.frappe.io).

| Who | Page | How they sign in |
| --- | --- | --- |
| Everyone | `/yuva-champions-league` | Home page: live match, registered teams, registration. No sign-in |
| Everyone | `/yuva-champions-league/live` | All matches. No sign-in |
| Unit, showing interest | `/yuva-champions-league/register` | No sign-in |
| Unit, after approval | `/yuva-champions-league/unit` | Frappe login page, `/login` |
| Team | `/yuva-champions-league/team/<key>` | The team's own link or QR code, no sign-in |
| Scorer | `/yuva-champions-league/score` | Frappe login page, `/login` |
| Match committee | `/yuva-champions-league/committee` | Frappe login page, `/login` |

Old addresses under `/league` still work. They open the same page under `/yuva-champions-league`.

## Install

```bash
bench get-app https://github.com/mpmuhammad/yuva.git
bench --site your-site install-app yuva
bench build --app yuva
```

## First steps

1. Set up an outgoing **Email Account** in Desk and make it the default. Without it nobody gets a password.
2. Give the committee members the role **Match Committee**.
3. Open `/yuva-champions-league/committee/settings` and make the first season.
4. Open **Units** and add the name of each unit. Share the registration form link or QR code shown there.

## How a season runs

1. A unit opens the form, chooses its name and shows interest, without a login: the president or the secretary, the club name of each team and its manager if there is one, the payment by UPI with a screenshot or in cash with the name of the person who received it, and the signed affidavit.
2. The contact person gets a private link by email. With it the unit can see the status, add papers that were not ready, or correct something. The committee is told when everything is here.
3. The committee accepts both, or sends them back with a note. Accepting makes the unit's login from the contact person's email and emails the username and a password, which the unit can keep or change, and a registration link and QR code for each team, and emails every link to the contact person, and to each manager their own team's link.
4. Whoever opens a team's link or scans its QR code adds that team's members, and submits the team. The committee checks the team and confirms.
5. The committee draws the groups and confirms them. This makes all matches, including the knockout.
6. Scorers enter goals and cards. The public pages refresh every 10 seconds.

## Rules worth knowing

- A System Manager can do everything the committee and the scorers do. Signed in, a System Manager can also fill in the form or a team page for a unit after the last date or after a team is submitted.
- A team link opens one team only. It never shows saved phone numbers or files.
- Member photos and club logos can be any size. They are made smaller before they are stored. Club logos are public, member photos are private.
- The unit can make a new link at any time. The old link and QR code stop working at once.
- No ID proof or date of birth is asked for. The member form has a tick box: the member will show the original ID when the committee asks. Payment proofs, affidavits and photos are private files.
- A signed-in unit can add the members itself, or share the team link or QR code.
- Each member has a jersey number from 1 to 99, used once in a team, and a jersey size, and each team has one captain. A team cannot be submitted without them. Mobile number, position and photo are optional.
- The same name with the same mobile number is accepted once in a season. The committee sees when a name is in two teams.
- The public pages return player names, numbers, positions and the captain, and nothing else about a player.
- A finished match can be corrected only by the committee, and not if it changes a knockout match that has started.
- Teams that are level on everything wait for the committee to draw lots.

## Development

```bash
cd apps/yuva && yarn dev                                # Vue app with live reload
bench --site your-site set-config allow_tests true
bench --site your-site run-tests --app yuva
```

Competition rules are in `yuva/league`, the API in `yuva/api`, and the Vue app in `frontend`.

## License

MIT
