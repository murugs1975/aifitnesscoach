# Consistent User Experience Guidelines

This document ensures a consistent user experience across all client applications (Mobile App, Admin Portal, Landing Page).

## Design Principles

### 1. Clarity First
- Use clear, concise language
- Avoid jargon and technical terms for end users
- Provide helpful error messages with actionable guidance

### 2. Responsive & Adaptive
- Mobile-first design approach
- Graceful degradation for older devices
- Support for various screen sizes and orientations

### 3. Accessibility
- WCAG 2.1 AA compliance minimum
- Screen reader support
- Color contrast ratios of 4.5:1 minimum
- Touch targets minimum 44x44 points

### 4. Performance
- First contentful paint < 1.5s
- Time to interactive < 3s
- Smooth 60fps animations

## Color Palette

### Primary Colors
```css
--primary-500: #6366F1;     /* Indigo - Primary actions */
--primary-600: #4F46E5;     /* Indigo dark - Hover states */
--primary-400: #818CF8;     /* Indigo light - Backgrounds */
```

### Secondary Colors
```css
--secondary-500: #10B981;   /* Emerald - Success, health */
--secondary-600: #059669;   /* Emerald dark */
```

### Semantic Colors
```css
--success: #10B981;         /* Green - Positive outcomes */
--warning: #F59E0B;         /* Amber - Caution states */
--error: #EF4444;           /* Red - Error states */
--info: #3B82F6;            /* Blue - Information */
```

### Neutral Colors
```css
--gray-50: #F9FAFB;         /* Background light */
--gray-100: #F3F4F6;        /* Background */
--gray-200: #E5E7EB;        /* Borders */
--gray-500: #6B7280;        /* Secondary text */
--gray-700: #374151;        /* Primary text */
--gray-900: #111827;        /* Headings */
```

## Typography

### Font Family
- **Primary:** Inter (sans-serif)
- **Monospace:** JetBrains Mono (code, metrics)

### Type Scale
| Name | Size | Line Height | Weight | Usage |
|------|------|-------------|--------|-------|
| Display | 36px | 1.2 | 700 | Hero headings |
| H1 | 30px | 1.2 | 600 | Page titles |
| H2 | 24px | 1.3 | 600 | Section titles |
| H3 | 20px | 1.4 | 600 | Card titles |
| Body | 16px | 1.5 | 400 | Main content |
| Small | 14px | 1.5 | 400 | Secondary text |
| Caption | 12px | 1.4 | 400 | Labels, hints |

## Spacing System

Use 4px base unit with consistent scale:

```css
--space-1: 4px;
--space-2: 8px;
--space-3: 12px;
--space-4: 16px;
--space-5: 20px;
--space-6: 24px;
--space-8: 32px;
--space-10: 40px;
--space-12: 48px;
--space-16: 64px;
```

## Component Guidelines

### Buttons

```
┌─────────────────────────────────────────────────────────────────┐
│  PRIMARY          SECONDARY         OUTLINE          GHOST      │
│  ┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐   │
│  │ Action  │     │ Action  │     │ Action  │     │ Action  │   │
│  └─────────┘     └─────────┘     └─────────┘     └─────────┘   │
│  Filled          Filled gray      Border only    No background  │
│  Important       Secondary        Tertiary       Minimal        │
└─────────────────────────────────────────────────────────────────┘
```

- Minimum touch target: 44x44 points
- Padding: 12px 24px
- Border radius: 8px
- Loading state: Show spinner, disable button

### Input Fields

```
┌─────────────────────────────────────────────────────────────────┐
│  Label                                                          │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │ Placeholder text                                           │ │
│  └───────────────────────────────────────────────────────────┘ │
│  Helper text or error message                                   │
└─────────────────────────────────────────────────────────────────┘
```

- Border radius: 8px
- Padding: 12px 16px
- Error state: Red border + error icon + message
- Focus state: Primary color ring

### Cards

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ Card Title                                    [Action]   │   │
│  │                                                          │   │
│  │ Card content goes here with proper padding              │   │
│  │ and spacing between elements.                           │   │
│  │                                                          │   │
│  │ ┌──────────────────────────────────────────────────┐   │   │
│  │ │ Nested element                                    │   │   │
│  │ └──────────────────────────────────────────────────┘   │   │
│  │                                                          │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

- Background: White
- Border radius: 12px
- Shadow: 0 1px 3px rgba(0,0,0,0.1)
- Padding: 24px

## Loading States

### Skeleton Screens
Use skeleton screens instead of spinners for content loading:

```
┌─────────────────────────────────────────────────────────────────┐
│  ████████████████████████                                       │
│  ████████████████████████████████████████████████              │
│  ████████████████████████████████████                          │
│                                                                  │
│  ████████  ████████  ████████                                   │
│  ████████  ████████  ████████                                   │
└─────────────────────────────────────────────────────────────────┘
```

### Progress Indicators
- Determinate: Show percentage when known
- Indeterminate: Use spinner for unknown duration
- Always provide context text

## Error Handling

### Error Messages Format
```
┌─────────────────────────────────────────────────────────────────┐
│  ⚠️ Error Title                                                  │
│                                                                  │
│  Clear explanation of what went wrong.                          │
│                                                                  │
│  [Try Again]  [Get Help]                                        │
└─────────────────────────────────────────────────────────────────┘
```

### Error Types & Copy
| Type | Title | Example Copy |
|------|-------|-------------|
| Network | Connection Error | Unable to connect. Check your internet and try again. |
| Auth | Session Expired | Your session has expired. Please sign in again. |
| Validation | Invalid Input | Please enter a valid email address. |
| Server | Something Went Wrong | We're having trouble. Please try again in a moment. |

## Empty States

Provide helpful guidance when no content exists:

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│                        ┌────────────┐                           │
│                        │    📊      │                           │
│                        └────────────┘                           │
│                                                                  │
│                  No workouts yet                                 │
│                                                                  │
│     Start your fitness journey by logging your first            │
│     workout or connecting a wearable device.                    │
│                                                                  │
│                    [Log Workout]                                 │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Animation Guidelines

### Timing
- Micro-interactions: 150-200ms
- Page transitions: 250-300ms
- Complex animations: 300-400ms

### Easing
- **ease-out:** For elements entering (decelerating)
- **ease-in:** For elements exiting (accelerating)
- **ease-in-out:** For state changes

### Motion Principles
1. Natural and physical
2. Purposeful (not decorative)
3. Responsive (immediate feedback)
4. Consistent across platform

## Platform-Specific Guidelines

### Mobile App (Flutter)
- Follow Material Design 3 / Cupertino guidelines
- Platform-adaptive navigation (bottom nav on Android, tab bar on iOS)
- Haptic feedback for important actions
- Offline-first with sync indicators

### Admin Portal (React)
- Desktop-first responsive design
- Data table with sorting, filtering, pagination
- Sidebar navigation with collapsible sections
- Keyboard shortcuts for power users

### Landing Page (Next.js)
- SEO-optimized with proper heading hierarchy
- Fast loading with optimized images
- Clear call-to-action above fold
- Social proof and testimonials
