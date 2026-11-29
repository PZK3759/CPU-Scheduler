---
name: Algorithmic Precision Desktop
colors:
  surface: '#ebfef0'
  surface-dim: '#ccdfd1'
  surface-bright: '#ebfef0'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#e5f8ea'
  surface-container: '#e0f3e4'
  surface-container-high: '#daeddf'
  surface-container-highest: '#d4e7d9'
  on-surface: '#0f1f16'
  on-surface-variant: '#404940'
  inverse-surface: '#24342b'
  inverse-on-surface: '#e3f5e7'
  outline: '#71796f'
  outline-variant: '#c0c9bd'
  surface-tint: '#2b6b3a'
  primary: '#003915'
  on-primary: '#ffffff'
  primary-container: '#0e5224'
  on-primary-container: '#83c48a'
  inverse-primary: '#93d69a'
  secondary: '#146a59'
  on-secondary: '#ffffff'
  secondary-container: '#a4f2db'
  on-secondary-container: '#1e715f'
  tertiary: '#00354b'
  on-tertiary: '#ffffff'
  tertiary-container: '#104c68'
  on-tertiary-container: '#8abcdd'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#aef3b4'
  primary-fixed-dim: '#93d69a'
  on-primary-fixed: '#002109'
  on-primary-fixed-variant: '#0e5224'
  secondary-fixed: '#a4f2db'
  secondary-fixed-dim: '#88d5c0'
  on-secondary-fixed: '#002019'
  on-secondary-fixed-variant: '#005142'
  tertiary-fixed: '#c6e7ff'
  tertiary-fixed-dim: '#9bcdee'
  on-tertiary-fixed: '#001e2d'
  on-tertiary-fixed-variant: '#104c68'
  background: '#ebfef0'
  on-background: '#0f1f16'
  surface-variant: '#d4e7d9'
typography:
  headline-lg:
    fontFamily: Inter
    fontSize: 1.25rem
    fontWeight: '600'
    lineHeight: 1.5rem
  headline-md:
    fontFamily: Inter
    fontSize: 1rem
    fontWeight: '600'
    lineHeight: 1.25rem
  headline-sm:
    fontFamily: Inter
    fontSize: 0.875rem
    fontWeight: '600'
    lineHeight: 1.125rem
  body-lg:
    fontFamily: JetBrains Mono
    fontSize: 0.875rem
    fontWeight: '500'
    lineHeight: 1.25rem
  body-md:
    fontFamily: JetBrains Mono
    fontSize: 0.75rem
    fontWeight: '400'
    lineHeight: 1rem
  body-sm:
    fontFamily: JetBrains Mono
    fontSize: 0.6875rem
    fontWeight: '400'
    lineHeight: 0.875rem
  label-md:
    fontFamily: Inter
    fontSize: 0.75rem
    fontWeight: '500'
    lineHeight: 1rem
  label-sm:
    fontFamily: Inter
    fontSize: 0.6875rem
    fontWeight: '600'
    lineHeight: 0.875rem
  metric-display:
    fontFamily: JetBrains Mono
    fontSize: 1.5rem
    fontWeight: '700'
    lineHeight: 1.75rem
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  gutter: 0.75rem
  gutter-compact: 0.5rem
  margin: 1rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 0.75rem
  space-lg: 1rem
  space-xl: 1.5rem
---

## Brand & Style

This design system draws direct inspiration from native Qt workstation utilities, scientific telemetry consoles, and industrial desktop tools. The aesthetic balances extreme functional clarity with understated precision, stripping away decorative visual noise in favor of data density, immediate structural legibility, and architectural rigor.

### Key Tenets
- **Desktop Engineering Utility**: Prioritize deterministic alignments, compact information architecture, and strict panel modularity suited for a fixed or scalable desktop viewport (optimized around 1280x800).
- **Tabular Rigor**: Metrics, numerical runtimes, cycle counts, and thread states receive primary typographic hierarchy through monospaced alignment, ensuring values never shift horizontal positions across simulation ticks.
- **Calibrated Feedback**: Interactive affordances emulate native desktop toolkit controls—subtle surface fills, high-contrast borders, direct state responses, and distinct categorical color coding for multi-process scheduling visualizations.

## Colors

The palette is engineered for prolonged operational focus, utilizing a calming, high-legibility forest green key tone backed by cool neutral slates.

### Functional Palette
- **Canvas Background**: `#F7F9F8` creates a light, low-strain backdrop that separates application framing from content containers.
- **Surface & Panel Tier**: `#FFFFFF` for primary workstation surfaces and cards; `#EEF3F0` for table headers, inactive segments, and structural dock headers.
- **Borders & Dividers**: `#D5DFD8` provides rigid, hairline (1px) visual boundaries essential for native Qt-like grid definition without introducing heavy visual weight.
- **Primary Brand Accent**: `#0E5224` (Deep Forest Green) is reserved for core actions, running execution states, selected tab indicators, and dominant telemetry flags.
- **Subtle Surface Tint**: `#E3F1E8` pairs with `#0E5224` for chips, quantum indicators, and lowest-latency metric highlights.
- **Text Hierarchy**: `#141D17` provides high-contrast optical readability for primary text, complemented by `#57685D` for auxiliary labels, parameters, and units.
- **Destructive/Critical**: `#C62828` handles cycle aborts, process deletions, and starvation warnings.

### Process & Gantt Simulation Spectrum
To distinguish discrete thread identities across timeline tracks and state tables:
- **P1**: `#0E5224`
- **P2**: `#2E7D6B`
- **P3**: `#3B6E8C`
- **P4 / Overflow**: `#B87D2E`
- **CPU IDLE**: `#E4EAE6` (border: `#D5DFD8`, text: `#57685D`)

## Typography

The typography couples the structural clarity of **Inter** for structural headers and system controls with the absolute mathematical precision of **JetBrains Mono** for all operational parameters.

- **Data Tables & Timelines**: All burst times, arrival times, remaining time quantum, turnaround metrics, and Gantt axis timestamps must strictly use `JetBrains Mono` with `tabular-nums` enabled.
- **Labels & System Menus**: All tab titles, button texts, field descriptors, and status alerts use `Inter` to provide immediate, readable contrast against data-rich numeric screens.
- **Scale Compactness**: Sizes remain restrained (0.6875rem to 1.25rem) to ensure complex metrics, multi-row scheduling registers, and split viewports integrate smoothly within a 1280x800 desktop canvas without truncation or forced overflow.

## Layout & Spacing

The layout operates on a desktop-first, multi-pane workbench paradigm derived from professional IDEs and Qt modular frames.

### Workbench Layout Architecture
- **Target Frame**: Optimized for a 1280x800 base viewport, partitioned into dedicated functional zones:
  - **Top Control Ribbon**: Fixed 44px height for algorithm selector (FCFS, SJF, Round Robin, Priority), playback controls (Run, Step, Reset, Clock Speed), and global status.
  - **Left Configuration Dock (320px–360px)**: Process parameter inputs, arrival queues, and burst definitions.
  - **Right Main Console (Flexible Flex/Grid)**: Gantt timeline visualizer spanning the top tier, followed by a dual-split bottom pane containing the Process Execution Table and Live Metric Summary Cards.
- **Rhythm & Grid**: Elements adhere to a strict 4px sub-grid with primary panel margins fixed at `1rem` (`16px`) and internal component gaps standardizing around `0.5rem` (`8px`) or `0.75rem` (`12px`).

## Elevation & Depth

To maintain authentic native Qt desktop software characteristics, the design system minimizes heavy drop shadows, relying instead on structural planes, surface contrast, and hairline borders.

- **Base Surfaces**: The main workspace window sits at `#F7F9F8`. Panels and modular utility frames use solid `#FFFFFF`.
- **Structural Outlines**: All interactive containers, input fields, Gantt segments, and tables utilize a continuous `1px solid #D5DFD8` boundary. Layering is conveyed through abutting border containment rather than cast shadows.
- **Subtle Inset / Active Depth**:
  - **Default Panels**: Flat `#FFFFFF` fill with `1px solid #D5DFD8`.
  - **Active State / Selection**: Primary elements display a prominent `1px solid #0E5224` outline accompanied by an immediate interior surface tint of `#E3F1E8`.
  - **Modal / Floating Tooltips**: Minimalist utility shadow: `0 2px 6px rgba(20, 29, 23, 0.08)`, encased in a `1px solid #D5DFD8` shell.

## Shapes

The design system enforces a clean, compact corner radius across the entire interface. 

- **Containers & Controls**: Cards, buttons, text inputs, table headers, and status badges consistently employ `0.25rem` (4px) to `0.5rem` (8px) corners to balance contemporary ergonomics with native desktop software rigidity.
- **Timeline Segments**: Gantt time blocks use crisp `4px` or squared ends when contiguous, clearly demarcating context switches and zero-latency cycle handoffs.

## Components

### 1. Buttons
- **Primary Action (Run / Compute)**: Solid fill `#0E5224`, text `#FFFFFF`, 8px height padding (`py-1.5 px-3`), `roundedness: 1` (rounded-md / 4–8px), border `1px solid #0E5224`. Hover: `#186330`. Active: `#093D19`.
- **Secondary / Utility (Step, Reset)**: Surface `#FFFFFF`, text `#141D17`, border `1px solid #D5DFD8`. Hover: `#EEF3F0`.
- **Destructive (Delete Row / Clear All)**: Surface `#FFFFFF`, text `#C62828`, border `1px solid #D5DFD8`. Hover: `#FFEBEE` with border `#EF9A9A`.

### 2. Data Tables & Process Queues
- **Headers**: Surface `#EEF3F0`, text `#57685D`, uppercase `label-sm` with bottom border `1px solid #D5DFD8`. Height `32px`.
- **Data Rows**: Monospaced `body-md` in `#141D17`, vertical cell borders `1px solid #EEF3F0`, bottom row border `1px solid #D5DFD8`. Striped alternating rows `#FFFFFF` and `#FBFDFB`.
- **Active Thread Row**: Left indicator border `3px solid #0E5224` with an ambient highlight fill `#E3F1E8`.

### 3. Gantt Chart Visualizer
- **Track Container**: Continuous inset track with `#EEF3F0` background, encased in `1px solid #D5DFD8`.
- **Process Blocks**: Color-coded blocks mapped to IDs (P1: `#0E5224`, P2: `#2E7D6B`, P3: `#3B6E8C`, P4: `#B87D2E`) with centered white `body-sm` typography and thin vertical separator dividers.
- **IDLE Cycles**: Fill `#E4EAE6` textured with diagonal micro-hatching or muted `#57685D` label.
- **Timestamp Axis**: Fixed increments set in `JetBrains Mono` `body-sm` (`#57685D`), vertically aligned with block transition markers.

### 4. Inputs & Steppers
- **Process Parameter Fields (Arrival, Burst, Priority)**: Compact inputs with `0.5rem` padding, font `JetBrains Mono`, surface `#FFFFFF`, border `1px solid #D5DFD8`. Focus ring: `1px solid #0E5224`.
- **Segmented Control (Algorithm Switcher)**: Grouped container with `#EEF3F0` track, active item raised in `#FFFFFF` with `1px solid #D5DFD8` border, bold `#0E5224` text.

### 5. Metric Highlight Cards
- **Structure**: Surface `#FFFFFF`, border `1px solid #D5DFD8`, padding `0.75rem`.
- **Top Label**: `label-sm` in `#57685D` (e.g., "AVG TURNAROUND TIME", "CPU UTILIZATION").
- **Metric Value**: Displayed in `JetBrains Mono` `metric-display` in `#141D17`.
- **Optimal Delta Badge**: Compact pill with `#E3F1E8` fill and `#0E5224` text (e.g., "+12.4% vs FCFS").