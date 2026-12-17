# Vaniva Design System (MVP)

## Identity
Refined, calm, warm, intelligent. Cream/lavender/baby-pink palette with readable dark text.

## Color tokens
- `cream` `#FFF8EE` — main background/canvas
- `baby_pink` `#F6DCE5` — soft highlights/secondary surfaces
- `lavender` `#E6DFF5` — secondary surfaces/panels/sidebar
- `lavender_deep` `#D8C9EA` — borders/active accents/primary buttons
- `text` `#2F2A33` — primary text
- `muted` `#6B6470` — secondary text
- `white` `#FFFFFF` — cards/input surfaces
- `danger` `#B85C5C` — errors (use sparingly)
- `success` `#5E8D6B` — success (use sparingly)

## Usage rules
- Cream is the default light background; avoid stark pure white as main canvas.
- Use lavender/baby pink for surfaces and accents, not for long-form text.
- Keep primary text dark and readable; check contrast for all states.
- Use deeper lavender for focus/active borders and key actions.
- Avoid neon/saturated purples/pinks, heavy gradients, childish decoration.
- Dark mode (planned): deep neutral surfaces with lavender/baby-pink accents.

## Typography
- Windows MVP: Georgia for brand/title, Segoe UI for UI/body, Consolas for settings/debug.
- Android scaffold: system sans with clear hierarchy (to be refined with Compose theme).

## Components
- Sidebar navigation (lavender)
- Cards (white with lavender_deep border)
- Primary action button (lavender_deep)
- Secondary action (baby_pink)
- Inputs (white/cream, dark text)


## Implemented in Windows MVP
- Centralized theme tokens in `windows_agent/app.py` (`THEMES` light/dark).
- Light/dark toggle in Settings area.
- Components: sidebar nav, cards, primary/secondary/ghost buttons, chat bubbles, composer, toasts, status dot, reminder cards.
- Typography: Segoe UI system with defined size/weight roles.
