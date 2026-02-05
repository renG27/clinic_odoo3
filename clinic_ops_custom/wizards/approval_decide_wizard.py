# -*- coding: utf-8 -*-
from odoo import fields, models, _

class ClinicApprovalDecideWizard(models.TransientModel):
    _name = "clinic.approval.decide.wizard"
    _description = "Approval Decision Wizard"

    approval_id = fields.Many2one("clinic.approval.request", required=True)
    decision = fields.Selection([("approved","Approve"),("rejected","Reject")], required=True, default="approved")
    note = fields.Char()

    def action_confirm(self):
        self.ensure_one()
        if self.decision == "approved":
            self.approval_id.action_approve(note=self.note)
        else:
            self.approval_id.action_reject(note=self.note)
        return {"type": "ir.actions.act_window_close"}
