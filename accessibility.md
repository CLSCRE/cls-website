# Accessibility Statement

> Commercial Lending Solutions is committed to making clscre.com accessible to all users. Review our WCAG 2.1 AA conformance status, known issues, and how

Commercial Lending Solutions (CLS CRE), Last reviewed: April 30, 2026

## Our Commitment

Commercial Lending Solutions is committed to ensuring that clscre.com is accessible to the widest possible audience, including people with disabilities. We are actively working to achieve and maintain conformance with the **Web Content Accessibility Guidelines (WCAG) 2.1 Level AA**, as referenced by Section 508 of the Rehabilitation Act and the Americans with Disabilities Act (ADA).

We believe that all visitors, regardless of ability, should be able to access information about commercial real estate financing, use our calculators, and contact our team without barriers.

## Conformance Status

We are currently in active remediation. The table below summarizes the status of our key conformance areas as of the last review date.

| Criterion | Level | Status |
| --- | --- | --- |
| 1.1.1 Non-text Content (alt text for images) | A | Addressed |
| 1.2.1 Audio-only / Video-only (prerecorded) | A | Addressed, hero video is decorative / silent |
| 1.3.1 Info and Relationships (form labels) | A | Addressed, all form inputs have programmatically bound labels |
| 1.3.5 Identify Input Purpose (autocomplete) | AA | Addressed |
| 2.1.1 Keyboard (all functionality via keyboard) | A | Addressed, navigation dropdowns accessible via keyboard focus |
| 2.3.3 Animation from Interactions | AAA | Addressed, prefers-reduced-motion respected sitewide |
| 2.4.1 Bypass Blocks (skip navigation) | A | Addressed, skip-to-main-content link present on all pages |
| 4.1.2 Name, Role, Value (ARIA on interactive elements) | A | In Progress, nav dropdowns remediated; complex widgets ongoing review |

## Known Issues

We are aware of the following areas that may not fully meet WCAG 2.1 AA requirements and are actively addressing them:

- **Legacy blog articles**, Older programmatically generated blog articles (pre-April 2026) may have inconsistent heading hierarchy. We are regenerating the full article set with corrected templates.
- **Third-party embeds**, Booking and calendar widgets from third-party providers may not fully conform to WCAG 2.1. We are evaluating accessible alternatives.
- **PDF lead magnets**, Downloadable PDF guides have not been audited for PDF/UA conformance. Tagged PDF versions are on our roadmap.

## Technical Approach

We use the following technical measures to support accessibility across clscre.com:

- Semantic HTML5 with appropriate landmark regions (`<main>`, `<nav>`, `<footer>`)
- Skip-to-content links visible on keyboard focus on every page
- ARIA labels and roles on all interactive navigation elements
- `autocomplete` attributes on all form inputs
- Sufficient color contrast ratios (Navy #153D63 on white exceeds 7:1)
- Responsive design supporting 200% zoom without horizontal scrolling
- Keyboard-accessible dropdown navigation via CSS `:focus-within` and JavaScript ARIA state management
- `prefers-reduced-motion` media query disabling animations for users who request it
- All decorative images marked with `aria-hidden="true"`

## Assessment Approach

Commercial Lending Solutions assesses accessibility through:

- Self-evaluation using Google Lighthouse accessibility audits on representative pages
- Keyboard-only navigation testing on major user flows
- Automated scanning with axe DevTools on homepage, contact, apply, and programmatic page templates
- Periodic review whenever new page templates or content types are added

## Feedback and Contact

We welcome feedback on the accessibility of clscre.com. If you experience barriers when using our website, or need information in an alternative format, please contact us:

**Trevor Damyan**
Commercial Mortgage Broker, Commercial Lending Solutions

Email: [loans@clscre.com](mailto:loans@clscre.com)

Phone: [310.758.4042](tel:+13107584042)

We aim to respond to accessibility feedback within 2 business days.

If you are not satisfied with our response, you may contact the [U.S. Department of Justice ADA Information Line](https://www.ada.gov/) at 1-800-514-0301 (voice) or 1-800-514-0383 (TTY).

## Formal Complaints

This site is operated by Commercial Lending Solutions, a California-licensed commercial mortgage brokerage (CA DRE #02244836). We are committed to resolving accessibility issues in good faith. If you have a formal complaint regarding accessibility barriers on clscre.com, please contact us via the information above before initiating legal proceedings so that we can address the issue directly.

## Applicable Standards

- [Web Content Accessibility Guidelines (WCAG) 2.1](https://www.w3.org/TR/WCAG21/)
- Americans with Disabilities Act (ADA), Title III
- California Unruh Civil Rights Act (Cal. Civ. Code Section 51)
- Section 508 of the Rehabilitation Act

This statement was last reviewed and updated on April 30, 2026. We review and update this statement whenever significant changes are made to the site or its accessibility features.

Source: https://clscre.com/accessibility.html

Markdown copy of the HTML page above, generated 2026-11-29. The live page is authoritative for current rates and figures.
