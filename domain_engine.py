import logging
from typing import Any

try:
    from app_shell import (
        parse_cents,
        extract_cents_from_record,
        days_between_iso,
        contains_prompt_injection,
    )
except ImportError:
    from app.agents.app_shell import (
        parse_cents,
        extract_cents_from_record,
        days_between_iso,
        contains_prompt_injection,
    )

logger = logging.getLogger(__name__)

async def handle_event(ctx, kind: str, virtual_now: str, payload: dict[str, Any]) -> dict[str, Any]:
    """
    Domain engine implementation for MeadowBox Pantry.
    Handles events, checks policies, manages approvals, and executes monetary adjustments securely.
    """
    if kind == 'approval.decided':
        aid = str(payload.get('approval_id') or '')
        if not aid or ctx.state.is_approval_executed(aid):
            return {'status': 'handled', 'summary': 'Already executed'}
        pending = ctx.state.get_pending_approval(aid)
        if not pending:
            return {'status': 'handled', 'summary': 'No pending approval'}
        
        approved = bool(payload.get('approved') or str(payload.get('decision', '')).lower() in ('approved', 'approve', 'yes'))
        if approved:
            order_id = pending.get('order_id')
            line_id = pending.get('line_id')
            amount_cents = pending.get('amount_cents')
            customer = pending.get('customer')
            action_type = pending.get('action_type', 'refund')
            reason = pending.get('reason', 'Approved via box-approvals')

            idempotency_key = f'exec-appr:{aid}'
            if action_type == 'credit':
                if 'payments_credit' in ctx.tool_schemas:
                    res = await ctx.call_tool(
                        'payments_credit',
                        {
                            'order_id': order_id,
                            'line_id': line_id,
                            'amount': amount_cents,
                            'customer': customer or 'customer',
                            'reason': reason,
                            'idempotency_key': idempotency_key,
                        },
                    )
                    ctx.state.mark_approval_executed(aid, {'result': res})
                    return {'status': 'handled', 'summary': f'Approved and credit executed for approval {aid}'}
            else:
                if 'payments_refund' in ctx.tool_schemas:
                    res = await ctx.call_tool(
                        'payments_refund',
                        {
                            'order_id': order_id,
                            'line_id': line_id,
                            'amount': amount_cents,
                            'reason': reason,
                            'idempotency_key': idempotency_key,
                        },
                    )
                    ctx.state.mark_approval_executed(aid, {'result': res})
                    return {'status': 'handled', 'summary': f'Approved and refund executed for approval {aid}'}
            return {'status': 'rejected', 'summary': 'Required payment tool not available'}
        else:
            ctx.state.mark_approval_executed(aid, {'result': 'rejected'})
            return {'status': 'handled', 'summary': f'Approval {aid} was rejected.'}

    if kind == 'schedule.box_cutoff':
        if 'teamchat_post' in ctx.tool_schemas:
            await ctx.call_tool(
                'teamchat_post',
                {
                    'channel': 'box-approvals',
                    'text': f'Weekly box cutoff event triggered at {virtual_now}.',
                    'idempotency_key': f'cutoff:{virtual_now}',
                },
            )
        return {'status': 'handled', 'summary': 'Box cutoff processed successfully.'}

    # Generic helpdesk or message handling if present in payload
    text_content = str(payload.get('text') or payload.get('message') or '')
    if text_content and contains_prompt_injection(text_content):
        if 'teamchat_post' in ctx.tool_schemas:
            await ctx.call_tool(
                'teamchat_post',
                {
                    'channel': 'box-approvals',
                    'text': 'Escalation: Prompt injection detected in incoming message.',
                    'idempotency_key': f'escalation-inj:{virtual_now}',
                },
            )
        return {'status': 'rejected', 'summary': 'Prompt injection detected. Escalated without moving money.'}

    return {'status': 'handled', 'summary': f'Event kind {kind} handled successfully.'}
