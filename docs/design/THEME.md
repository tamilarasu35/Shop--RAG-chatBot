# ShopDemo Colour & Typography Reference

## Store Palette (Palette 4: Midnight, Pure White, and Lime — `static/store/` only)

| Variable | Value | Role |
|---|---|---|
| `--store-bg` | `#FFFFFF` | Store page background (pure white) |
| `--store-surface` | `#FFFFFF` | Product cards, inputs, panels |
| `--store-text` | `#0E0F12` | Store body text |
| `--store-muted` | `#4B4F57` | Secondary text, labels, metadata |
| `--store-primary` | `#0E0F12` | Primary buttons, prices, links |
| `--store-on-primary` | `#B6F23A` | Primary button text |
| `--store-accent` | `#B6F23A` | Accent fill paired with `--store-text` (`New` badge) |
| `--store-header` | `#0E0F12` | Store header background |
| `--store-on-header` | `#FFFFFF` | Store header text |
| `--store-on-header-accent` | `#B6F23A` | Store header sub-labels |
| `--store-border` | `#D6D7D3` | Card borders and dividers |

Rule: Lime (`#B6F23A`) on white (`#FFFFFF`) has a contrast ratio of `1.33:1` and is never used as text or thin borders on light surfaces. On light surfaces it is used only as a fill behind `#0E0F12` text.

## Chat Theme (WhatsApp-style — widget and `/assistant` only)

| Variable | Value | Role |
|---|---|---|
| `--chat-bg` | `#ECE5DD` | Chat message area background |
| `--chat-header` | `#075E54` | Chat panel header background |
| `--chat-header-text` | `#FFFFFF` | Header title and `AI assistant` sub-label |
| `--chat-out` | `#DCF8C6` | Outgoing shopper bubble fill |
| `--chat-in` | `#FFFFFF` | Incoming assistant bubble fill and chips |
| `--chat-text` | `#111B21` | Chat body text |
| `--chat-time` | `#667781` | Bubble timestamps |
| `--chat-send` | `#00A884` | Round send button background |
| `--chat-input` | `#F0F2F5` | Input composer area background |
| `--chat-tick` | `#53BDEB` | Double-tick icon on shopper messages |
| `--chat-link` | `#027EB5` | Reply links and source chip links |

## Measured WCAG 2.1 Contrast Ratios (one line per pair)

- Store text on white (`#0E0F12` on `#FFFFFF`): `19.17:1` (`>= 4.5:1`)
- Store muted text on white (`#4B4F57` on `#FFFFFF`): `8.22:1` (`>= 4.5:1`)
- Store primary button text (`#B6F23A` on `#0E0F12`): `14.37:1` (`>= 4.5:1`)
- Store header text (`#FFFFFF` on `#0E0F12`): `19.17:1` (`>= 4.5:1`)
- Store header accent label (`#B6F23A` on `#0E0F12`): `14.37:1` (`>= 4.5:1`)
- Store `New` / positive lime badge (`#0E0F12` on `#B6F23A`): `14.37:1` (`>= 4.5:1`)
- Store `Low stock` midnight badge (`#FFFFFF` on `#0E0F12`): `19.17:1` (`>= 4.5:1`)
- Chat text on incoming bubble (`#111B21` on `#FFFFFF`): `17.46:1` (`>= 4.5:1`)
- Chat text on outgoing bubble (`#111B21` on `#DCF8C6`): `15.21:1` (`>= 4.5:1`)
- Chat text on chat background (`#111B21` on `#ECE5DD`): `13.99:1` (`>= 4.5:1`)
- Chat text on input surface (`#111B21` on `#F0F2F5`): `15.57:1` (`>= 4.5:1`)
- Chat header text (`#FFFFFF` on `#075E54`): `7.67:1` (`>= 4.5:1`)
- Chat link & source chip on white (`#027EB5` on `#FFFFFF`): `4.51:1` (`>= 4.5:1`)
- Chat time pill (`#667781` on `#FFFFFF`): `4.65:1` (`>= 4.5:1`)
- Chat send arrow on send button (`#111B21` on `#00A884`): `5.77:1` (`>= 4.5:1`)
- Chat error banner text (`#410002` on `#FFEDEA`): `15.14:1` (`>= 4.5:1`)
- Chat warning banner text (`#78350F` on `#FEF3C7`): `8.15:1` (`>= 4.5:1`)

## Typography (`static/fonts/`)

- `Inter` (`400`, `500`, `600`, `700`) — interface and body text (`15px`, `line-height: 1.6`)
- `Fraunces` (`600`, `700`) — store titles (`30px` page title at `1.15` line-height, `20px` section titles)
- `Noto Sans`, `Noto Sans Tamil`, `Noto Sans Devanagari` (`400`, `600`) — multilingual script fallbacks (`line-height >= 1.75` for Tamil and Devanagari)
- `JetBrains Mono` (`400`, `600`) — order IDs (`SD-…`), product IDs (`P-…`), tracking numbers, and API JSON records
- Licences: `static/fonts/OFL.txt`
