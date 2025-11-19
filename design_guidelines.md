# MarketMind Design Guidelines

## Design Approach

**System Selected**: Material Design principles adapted for data dashboards
**Justification**: MarketMind is a utility-focused analytics tool requiring clear data presentation, functional hierarchy, and professional aesthetics suitable for university marketing teams. Material Design's elevation system and structured layouts excel at organizing dense information while maintaining visual clarity.

## Typography

**Font Stack**:
- Primary: 'Inter' (Google Fonts) - body text, labels, data
- Headings: 'Inter' with increased weight (600-700)
- Data/Metrics: 'Inter' with tabular-nums for alignment

**Hierarchy**:
- H1 (Page Title): text-4xl font-bold (36px)
- H2 (Section Headers): text-2xl font-semibold (24px)
- H3 (Card Titles): text-lg font-semibold (18px)
- Body: text-base (16px)
- Small/Labels: text-sm (14px)
- Data Values: text-xl to text-3xl font-bold for metrics

## Layout System

**Spacing Primitives**: Use Tailwind units of **4, 6, 8, 12, 16** (e.g., p-4, mb-8, gap-6)

**Container Strategy**:
- Max-width: max-w-7xl mx-auto
- Section padding: px-6 py-12 on mobile, px-8 py-16 on desktop
- Card spacing: gap-6 for grids

**Grid Layouts**:
- Summary cards: grid-cols-1 md:grid-cols-2 lg:grid-cols-4
- Chart section: Single column on mobile, can use 2-column on xl screens if needed

## Component Library

### Landing Page (index.html)

**Hero Section**:
- Clean, centered layout with max-w-2xl container
- Vertical stack: Logo/icon → Title → Subtitle → Upload form
- Minimal decoration, focus on clarity and function
- Background: Subtle gradient or solid with texture

**Upload Form**:
- Large, bordered dropzone area with dashed border (border-2 border-dashed)
- Clear file input styling with prominent "Choose File" button
- "Analyze Campaigns" button: Large (px-8 py-3), rounded-lg
- "Use Sample Data" link: Styled as secondary action (text link with icon)
- Form elements stacked vertically with mb-6 spacing

### Dashboard Page (results.html)

**Summary Cards** (4 metrics across top):
- Elevation: shadow-md with rounded-xl borders
- Padding: p-6
- Structure: Small label (text-sm) → Large value (text-3xl font-bold) → Optional icon
- Responsive: Stack to 1 column on mobile, 2 on tablet, 4 on desktop
- Subtle background with border-l-4 accent strip

**AI Insights Section**:
- Contained card with rounded-xl and shadow-md
- Icon beside heading (lightbulb or sparkles)
- Insights as list items with bullet points or numbered
- Each insight: p-3 with subtle hover background
- Padding: p-6 to p-8

**Campaign Table**:
- Full-width responsive table with rounded-xl container
- Sticky header (position-sticky top-0)
- Alternating row backgrounds for readability
- Right-align numeric columns
- Padding: px-4 py-3 for cells
- Scrollable on mobile with horizontal overflow

**Charts Section**:
- Each chart in a rounded-xl card with shadow-md
- Chart height: h-80 (320px) minimum
- Padding around canvas: p-6
- Titles: text-lg font-semibold mb-4
- Stack vertically on mobile, can use grid-cols-2 on xl if space permits

**Navigation**:
- Top navbar: Clean, minimal with app name/logo left, optional "New Analysis" link right
- Sticky positioning (sticky top-0) with backdrop blur
- Height: h-16, padding: px-6

## Visual Hierarchy

**Elevation Layers**:
1. Page background: Neutral light
2. Cards/containers: shadow-md with rounded-xl
3. Interactive elements: shadow-lg on hover
4. Modals/dropdowns: shadow-xl

**Spacing Rhythm**:
- Between sections: mb-12 to mb-16
- Between cards in grid: gap-6
- Within cards: p-6 to p-8
- Form element spacing: mb-6

## Component Specifications

**Buttons**:
- Primary: px-6 py-3, rounded-lg, font-semibold
- Secondary: px-4 py-2, rounded-lg, border variant
- Icon buttons: p-2, rounded-full

**Form Inputs**:
- Rounded-lg borders
- Padding: px-4 py-3
- Focus ring with offset
- Clear labels above inputs (mb-2)

**Data Display**:
- Metric cards: Value emphasized with large, bold typography
- Tables: Clean borders, consistent cell padding
- Charts: Minimal decoration, clear axes and labels

## Accessibility

- All interactive elements: min-height of 44px (h-11)
- Focus indicators: ring-2 ring-offset-2 on all interactive elements
- Form labels: Always visible, properly associated
- Sufficient contrast ratios for all text (WCAG AA minimum)
- Table headers: Proper semantic markup with scope attributes

## Images

**No hero images required** for this utility dashboard. The landing page should be clean and functional with focus on the upload form. If any decorative elements are needed:
- Small icon/logo at top of landing page (w-16 h-16)
- Optional subtle pattern background (very light opacity)
- Chart.js handles all data visualizations

The dashboard prioritizes clarity and data presentation over imagery.