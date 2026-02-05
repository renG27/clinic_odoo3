# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError

class ClinicApprovalRequest(models.Model):
    _name = "clinic.approval.request"
    _description = "Lightweight Approval Request"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "create_date desc"

    clinic_id = fields.Many2one("clinic.clinic", required=True, index=True)
    request_type = fields.Selection([("purchase","Purchase"),("stock_adjustment","Stock Adjustment")], required=True, index=True)
    reference_model = fields.Char(required=True)
    reference_id = fields.Integer(required=True)
    amount = fields.Float(default=0.0)
    reason = fields.Char()

    status = fields.Selection([("pending","Pending"),("approved","Approved"),("rejected","Rejected")], default="pending", tracking=True)
    decided_by = fields.Many2one("res.users", readonly=True)
    decided_at = fields.Datetime(readonly=True)
    decision_note = fields.Char()

    def action_open_decide(self):
        self.ensure_one()
        action = self.env.ref("clinic_ops_custom.action_approval_decide_wizard").read()[0]
        action["context"] = {"default_approval_id": self.id}
        return action

    def _apply_decision(self, status, note=None):
        self.ensure_one()
        if not self.env.user.has_group("clinic_ops_custom.group_ops_owner_finance"):
            raise UserError(_("Only Owner/Finance can decide approvals."))
        self.write({
            "status": status,
            "decided_by": self.env.user.id,
            "decided_at": fields.Datetime.now(),
            "decision_note": note or "",
        })
        try:
            self.env["clinic.audit.log"].log(
                event="approval.%s" % status,
                model="clinic.approval.request",
                res_id=self.id,
                clinic_id=self.clinic_id.id,
                reason=note or status,
                new_value={"status": status},
                metadata={"request_type": self.request_type, "ref": f"{self.reference_model}:{self.reference_id}"},
            )
        except Exception:
            pass

    def action_approve(self, note=None):
        for r in self:
            r._apply_decision("approved", note=note)

    def action_reject(self, note=None):
        for r in self:
            r._apply_decision("rejected", note=note)
