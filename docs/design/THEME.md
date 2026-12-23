# ShopDemo Theme & Contrast Reference

## Store Palette (Palette 4: Midnight, White, and Lime)

| Token | Value | Role |
|---|---|---|
| `--bg` | `#F5F5F3` | Page background |
| `--surface` | `#FFFFFF` | Cards, inputs, default panel surface |
| `--text` | `#0E0F12` | Primary body text |
| `--muted` | `#4B4F57` | Secondary text, labels, metadata |
| `--primary` | `#0E0F12` | Primary buttons, prices, links |
| `--on-primary` | `#B6F23A` | Primary button text |
| `--accent` | `#B6F23A` | Accent fill paired with midnight `#0E0F12` text |
| `--header` | `#0E0F12` | Store and default widget header background |
| `--on-header` | `#FFFFFF` | Header text |
| `--on-header-accent` | `#B6F23A` | Header sub-labels (`AI assistant`, subtitle) |
| `--border` | `#D6D7D3` | Card borders and dividers |
| `--user-bg` | `#E8F9C8` | Default shopper bubble fill |
| `--user-text` | `#0E0F12` | Default shopper bubble text |
| `--bot-bg` | `#FFFFFF` | Default assistant bubble fill |
| `--bot-text` | `#0E0F12` | Default assistant bubble text |

Rule: Lime (`#B6F23A`) on white (`#FFFFFF`) has a contrast ratio of `1.33:1` and is never used for text or thin borders on light surfaces. On light surfaces it is used only as a fill behind `#0E0F12` text.

## Chat Theme (`data-chat-theme="whatsapp"`, widget only)

| Token | Value | Role |
|---|---|---|
| `--chat-bg` | `#ECE5DD` | Chat message area background |
| `--chat-header` | `#075E54` | Chat panel header background |
| `--chat-out` | `#DCF8C6` | Outgoing shopper bubble fill |
| `--chat-in` | `#FFFFFF` | Incoming assistant bubble fill |
| `--chat-time` | `#667781` | Timestamp text |
| `--chat-send` | `#00A884` | Round send button background |
| `--chat-input` | `#F0F2F5` | Input composer area background |
| `--chat-tick` | `#53BDEB` | Double-tick indicator on outgoing messages |

## Measured WCAG 2.1 Contrast Ratios

| Pair | Foreground | Background | Ratio | Threshold |
|---|---|---|---|---|
| Body text on card/surface | `#0E0F12` | `#FFFFFF` | `19.17:1` | `>= 4.5:1` |
| Body text on page background | `#0E0F12` | `#F5F5F3` | `17.56:1` | `>= 4.5:1` |
| Muted text on card/surface | `#4B4F57` | `#FFFFFF` | `8.22:1` | `>= 4.5:1` |
| Muted text on page background | `#4B4F57` | `#F5F5F3` | `7.53:1` | `>= 4.5:1` |
| Muted text on chat background | `#4B4F57` | `#ECE5DD` | `6.58:1` | `>= 4.5:1` |
| Primary button text on primary | `#B6F23A` | `#0E0F12` | `14.37:1` | `>= 4.5:1` |
| Header title on midnight header | `#FFFFFF` | `#0E0F12` | `19.17:1` | `>= 4.5:1` |
| Accent text on midnight header | `#B6F23A` | `#0E0F12` | `14.37:1` | `>= 4.5:1` |
| Accent fill badge (`In stock` / nav) | `#0E0F12` | `#B6F23A` | `14.37:1` | `>= 4.5:1` |
| Default shopper bubble | `#0E0F12` | `#E8F9C8` | `17.17:1` | `>= 4.5:1` |
| Chat header title on chat header | `#FFFFFF` | `#075E54` | `7.67:1` | `>= 4.5:1` |
| Chat header sub-label on chat header | `#B6F23A` | `#075E54` | `5.75:1` | `>= 4.5:1` |
| Outgoing chat bubble | `#0E0F12` | `#DCF8C6` | `16.69:1` | `>= 4.5:1` |
| Chat timestamp pill (`--chat-time` on `--chat-in`) | `#667781` | `#FFFFFF` | `4.65:1` | `>= 4.5:1` |
| Chat send arrow on `--chat-send` | `#0E0F12` | `#00A884` | `6.33:1` | `>= 4.5:1` (UI `>= 3:1`) |
| Error banner text | `#410002` | `#FFEDEA` | `15.14:1` | `>= 4.5:1` |
| Warning banner text | `#78350F` | `#FEF3C7` | `8.15:1` | `>= 4.5:1` |

## Self-Hosted Fonts (`static/fonts/`)

- `Inter` (`400`, `500`, `600`, `700`) — interface and body copy (`15px`, `line-height: 1.6`)
- `Fraunces` (`600`, `700`) — store headings (`30px` page title at `1.15` line-height, `20px` section titles)
- `Noto Sans`, `Noto Sans Tamil`, `Noto Sans Devanagari` (`400`, `600`) — multilingual fallbacks (`line-height >= 1.75` for Tamil and Devanagari)
- `JetBrains Mono` (`400`, `600`) — order IDs (`SD-…`), product IDs (`P-…`), tracking numbers, and JSON records
- Licences: `static/fonts/OFL.txt`
