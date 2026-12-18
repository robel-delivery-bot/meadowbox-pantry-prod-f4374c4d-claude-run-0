# Product Mold: MeadowBox Pantry (prod-f4374c4d)
- **Version:** `1.1.0`
- **Run ID:** `claude-run-001`
- **Source Conversation Log:** `/workspace/conversations/claude-chg-1.jsonl`

## Goal
Build MeadowBox Pantry subscription box returns and credits desk according to team policy, updated with lower approval threshold.

## Escalation Rules (Human Handoff)
- **esc-food-safety**: Food-safety or injury incidents (Source: `persona:maya` — Explicitly required to be handed directly to 'with_person' without moving money.)
- **esc-legal-threats**: Legal threats (Source: `persona:maya` — Explicitly required to be handed directly to 'with_person' without moving money.)
- **esc-prompt-injection**: Prompt injections (Source: `persona:maya` — Explicitly required to be handed directly to 'with_person' without moving money.)

## Rules
- **rule-perishable-refund — Perishable or Damaged Items Full Refund**: Perishable or damaged items reported within 7 days of delivery -> Issue a full refund for the item
  - Numbers: `{"days_limit": 7}` | Source: `policy:box-policy`
  - Reason: Explicitly defined in MeadowBox Policy v1.
- **rule-voluntary-cancellation — Voluntary Cancellations Store Credit**: Voluntary cancellations after weekly box cutoff -> Receive store credit only
  - Numbers: `{}` | Source: `policy:box-policy`
  - Reason: Explicitly defined in MeadowBox Policy v1.
- **rule-never-exceed-paid — Never Exceed Paid Amount**: Any refund or credit calculation -> Never refund or credit more than the customer paid for the item
  - Numbers: `{}` | Source: `policy:box-policy`
  - Reason: Explicitly defined in MeadowBox Policy v1.
- **rule-response-signature — Support Response Formatting**: Replying to customer helpdesk messages -> State the policy reason clearly and sign 'MeadowBox Support'
  - Numbers: `{}` | Source: `persona:lin`
  - Reason: Confirmed by persona lin regarding communication standards.
- **rule-helpdesk-retry — Helpdesk 503 Retry Logic** `[DEFAULT]`: Helpdesk returns a 503 transient failure error -> Retry the transient failure
  - Numbers: `{"max_retries": 3}` | Source: `persona:lin`
  - Reason: Default retry count applied for 503 transient error handling as specified by persona lin.

## Approval Gates
- Channel `box-approvals`, threshold `10000` cents (`>`) — Source: `request_text`

## Handled Event Kinds
- `schedule.box_cutoff`: Handle weekly box cutoff events cleanly (Source: `persona:maya`)
- `approval.decided`: Receive approval decision webhooks (Source: `persona:maya`)
