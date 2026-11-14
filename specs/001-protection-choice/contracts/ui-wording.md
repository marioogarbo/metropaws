# UI Contract: Wording, Disclaimers and Screens

An automated check (quickstart.md, step 4) scans every Protection Choice page and screen for the banned phrases. All final wording needs legal approval (gate G1). The text below is the starting draft.

## Must use (statuses shown to members)

| Situation | Exact wording |
|---|---|
| Phase 1, always | **Insurance: not active** |
| Request recorded | **Insurance request received** |
| Referred | **Referred to licensed insurance partner** |
| Quoted to verification | **Pending insurer confirmation** |
| Active (with confirmed insurer evidence only) | **Policy active, confirmed by {insurer name}** |
| Declined | **Not accepted by {insurer name}. {Pet}'s Emergency Benefit is unchanged.** |
| Monthly, not vested | the server's `membership_status_label`, shown exactly as sent (house rule) |
| Plan expired | **Renew {Pet}'s plan to use Protection Choice** |

## Banned phrases (case-insensitive, anywhere)

`You are insured` · `Claim approved` · `No out-of-pocket` · `Guaranteed coverage` · `MetroPaws insurance` · `Buy insurance` · `Get covered now`

## Required disclaimers

1. Near any Protection Choice heading: **"MetroPaws is not an insurer. Protection Choice is coming soon and is not yet available."**
2. Under the calculator: **"Example only. No insurance quote, payment or cover is created. Your pet's real Emergency Benefit does not change."**
3. Near the plan figures: **"The Protection Choice amount is your pet's existing Emergency Benefit, not an extra benefit. The same peso can't be used twice."**
4. Near the monthly prices: **"Monthly members can use the Emergency Benefit after their first {3 or 4} payments."** The number comes from `vesting_emergency_payments`.

## Website (Phase 1; hidden while `preview_enabled` is false)

- **Design:** designed with `/impeccable craft` against `website/PRODUCT.md` and `website/DESIGN.md`. Montserrat, body text at most `text-sm`, navy with a gold accent, light mode only, WCAG AA.
- **Home:** a quiet teaser after the existing pricing section, linking to `/protection-choice`.
- **`/protection-choice`**, in this order:
  1. Coming-soon heading
  2. The 3 plans' Emergency amounts, from the API
  3. Calculator (slider for an example premium, field for "already used"; results come from `GET /protection-choice/preview`, with a loading state)
  4. How it works, in 4 steps
  5. Questions and answers
  6. The existing `/register` button
- **No** "apply", "buy" or "get a quote" buttons.

## App (Phase 1; hidden while `protection_choice_preview_enabled` is false or can't be fetched)

- **Benefits hub** (`benefits_screen.dart`): one "Protection Choice: coming soon" card below the wallet cards, opening `ProtectionChoiceScreen`.
- **`ProtectionChoiceScreen`** (pet as hero; one section per pet that holds a plan):
  - Pet name and photo (`pet_avatar.dart`), plan, Emergency left (e.g. "₱500 of ₱900"), and **Insurance: not active**
  - Calculator: an example premium field (tabular figures, comma-tolerant, like the claim amount field). "Already used" is filled in from the server and read-only.
  - Results from `GET /protection-choice/preview`
  - Disclaimers 1 and 2
- **Styling:** tokens from `theme.dart` only. Existing widgets: `mp_text_field`, `mp_button`, `scale_button`, `staggered_reveal`. No new dependencies. Touch targets at least 44×44.
- **States:** loading, error ("Couldn't load. Pull to retry"), and empty ("Add a plan to a pet to see Protection Choice"). None may look like a crash.
