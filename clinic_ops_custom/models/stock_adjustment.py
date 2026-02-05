# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

class ClinicStockAdjustment(models.Model):
    _name = "clinic.stock.adjustment"
    _description = "Stock Adjustment"
    _inherit = ["mail.thread"]
    _order = "create_date desc"

    clinic_id = fields.Many2one("clinic.clinic", required=True, index=True)
    name = fields.Char(default=lambda self: _("Adjustment"), required=True)
    adjustment_type = fields.Selection([("initial","Initial Adjustment"),("quick","Quick Adjustment")], default="quick", required=True)
    reason = fields.Char(required=True)
    status = fields.Selection([("draft","Draft"),("waiting_approval","Waiting Approval"),("applied","Applied"),("canceled","Canceled")], default="draft", tracking=True)
    line_ids = fields.One2many("clinic.stock.adjustment.line", "adjustment_id", string="Lines")

    approval_id = fields.Many2one("clinic.approval.request", readonly=True)

    def _requires_approval(self):
        self.ensure_one()
        settings = self.env["clinic.ops.settings"].search([("clinic_id","=",self.clinic_id.id)], limit=1)
        if not settings:
            return self.adjustment_type == "initial"
        if self.adjustment_type == "initial":
            return True
        return bool(settings.approval_adjustment_required and self.adjustment_type == "initial")

    def action_submit(self):
        self.ensure_one()
        if not self.line_ids:
            raise UserError(_("Add at least one line."))
        if self._requires_approval():
            appr = self.env["clinic.approval.request"].create({
                "clinic_id": self.clinic_id.id,
                "request_type": "stock_adjustment",
                "reference_model": "clinic.stock.adjustment",
                "reference_id": self.id,
                "amount": 0.0,
                "reason": self.reason,
            })
            self.write({"status": "waiting_approval", "approval_id": appr.id})
        else:
            self.action_apply()

    def action_apply(self):
        self.ensure_one()
        if self.status not in ("draft","waiting_approval"):
            raise UserError(_("Only Draft/Waiting Approval can be applied."))
        if self.status == "waiting_approval" and self.approval_id and self.approval_id.status != "approved":
            raise UserError(_("Approval required before applying."))
        for l in self.line_ids:
            l.product_id._apply_qty_delta(l.qty_delta, reason=self.reason, metadata={"adjustment_id": self.id})
        self.write({"status": "applied"})
        try:
            self.env["clinic.audit.log"].log(
                event="adjustment.applied",
                model="clinic.stock.adjustment",
                res_id=self.id,
                clinic_id=self.clinic_id.id,
                reason=self.reason,
                new_value={"status": "applied"},
            )
        except Exception:
            pass

    def action_cancel(self):
        self.ensure_one()
        self.write({"status": "canceled"})

class ClinicStockAdjustmentLine(models.Model):
    _name = "clinic.stock.adjustment.line"
    _description = "Stock Adjustment Line"

    adjustment_id = fields.Many2one("clinic.stock.adjustment", required=True, ondelete="cascade")
    product_id = fields.Many2one("clinic.product", required=True, domain="[('active','=',True)]")
    qty_delta = fields.Float(required=True, help="Positive to add stock, negative to reduce.")
