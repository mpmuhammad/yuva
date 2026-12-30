# Yuva League

Registration, draw, live scores and points tables for the Yuva Thiruvallur inter-branch football league.
Built for Frappe v16 with Vue 3 and [Frappe UI](https://ui.frappe.io).

| Who | Page | How they sign in |
| --- | --- | --- |
| Public and teams | `/league` | No sign-in |
| Branch | `/league/register`, then `/league/branch` | Link sent by email |
| Scorer | `/league/score` | Link sent by email |
| Match committee | `/league/committee` | Password, at `/login` |

## Install

```bash
bench get-app https://github.com/mpmuhammad/yuva.git
bench --site your-site install-app yuva
bench build --app yuva
```

## First steps

1. Set up an outgoing **Email Account** in Desk and make it the default. Without it no sign-in links are sent.
2. Give the committee members the role **Match Committee**.
3. Open `/league/committee/settings`, make the first season and add the branches.

## How a season runs

1. A branch registers, pays, and uploads the payment proof and the signed affidavit.
2. The committee accepts both, or sends them back with a note. Accepting opens the branch's teams.
3. The branch adds the players and submits each team. The committee checks the IDs and confirms.
4. The committee draws the groups and confirms them. This makes all matches, including the knockout.
5. Scorers enter goals and cards. The public pages refresh every 10 seconds.
6. After the final, the committee deletes the players' ID files on the Groups and matches page.

## Rules worth knowing

- Aadhaar: only the last 4 digits are stored. Payment proofs, affidavits, photos and IDs are private files.
- The public pages return player names and player numbers, and nothing else about a player.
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
