# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError

class ClinicPurchase(models.Model):
    _name = "clinic.purchase"
    _description = "Purchase (Custom Simple Flow)"
    _inherit = ["mail.thread"]
    _order = "create_date desc"

    clinic_id = fields.Many2one("clinic.clinic", required=True, index=True)
    name = fields.Char(default=lambda self: _("Purchase"), required=True)
    vendor_name = fields.Char(required=True)
    order_date = fields.Date(default=fields.Date.context_today)
    status = fields.Selection([("draft","Draft"),("waiting_approval","Waiting Approval"),("ordered","Ordered"),("receiving","Receiving"),("completed","Completed"),("issue","Issue"),("canceled","Canceled")],
                              default="draft", tracking=True)

    line_ids = fields.One2many("clinic.purchase.line", "purchase_id", string="Items")
    total_amount = fields.Float(compute="_compute_total", store=True)

    approval_id = fields.Many2one("clinic.approval.request", readonly=True)
    bill_id = fields.Many2one("clinic.bill", readonly=True)

    @api.depends("line_ids.subtotal")
    def _compute_total(self):
        for r in self:
            r.total_amount = sum(r.line_ids.mapped("subtotal"))

    def _threshold_requires_approval(self):
        self.ensure_one()
        settings = self.env["clinic.ops.settings"].search([("clinic_id","=",self.clinic_id.id)], limit=1)
        thr = settings.approval_purchase_threshold if settings else 0.0
        return float(self.total_amount or 0.0) > float(thr or 0.0)

    def action_submit(self):
        self.ensure_one()
        if not self.line_ids:
            raise UserError(_("Add at least one item."))
        if self._threshold_requires_approval():
            appr = self.env["clinic.approval.request"].create({
                "clinic_id": self.clinic_id.id,
                "request_type": "purchase",
                "reference_model": "clinic.purchase",
                "reference_id": self.id,
                "amount": self.total_amount,
                "reason": _("Purchase approval"),
            })
            self.write({"status": "waiting_approval", "approval_id": appr.id})
        else:
            self.action_order()

    def action_order(self):
        self.ensure_one()
        if self.status not in ("draft","waiting_approval"):
            raise UserError(_("Only Draft/Waiting Approval can be ordered."))
        if self.status == "waiting_approval" and self.approval_id and self.approval_id.status != "approved":
            raise UserError(_("Approval required before ordering."))
        self.write({"status": "ordered"})

    def action_start_receiving(self):
        self.ensure_one()
        if self.status != "ordered":
            raise UserError(_("Only Ordered can move to Receiving."))
        self.write({"status": "receiving"})

    def action_mark_received(self, has_issue=False):
        self.ensure_one()
        if self.status != "receiving":
            raise UserError(_("Only Receiving can be completed."))
        self.write({"status": "issue" if has_issue else "completed"})
        # Auto-create bill
        if not self.bill_id:
            bill = self.env["clinic.bill"].create({"clinic_id": self.clinic_id.id, "purchase_id": self.id, "amount": self.total_amount})
            self.write({"bill_id": bill.id})

    def action_cancel(self):
        self.ensure_one()
        self.write({"status": "canceled"})

class ClinicPurchaseLine(models.Model):
    _name = "clinic.purchase.line"
    _description = "Purchase Line"

    purchase_id = fields.Many2one("clinic.purchase", required=True, ondelete="cascade")
    product_id = fields.Many2one("clinic.product", required=True)
    qty = fields.Float(default=1.0, required=True)
    price_unit = fields.Float(default=0.0, required=True)
    subtotal = fields.Float(compute="_compute_subtotal", store=True)

    @api.depends("qty","price_unit")
    def _compute_subtotal(self):
        for r in self:
            r.subtotal = float(r.qty or 0.0) * float(r.price_unit or 0.0)

class ClinicBill(models.Model):
    _name = "clinic.bill"
    _description = "Vendor Bill (Custom)"
    _inherit = ["mail.thread"]
    _order = "create_date desc"

    clinic_id = fields.Many2one("clinic.clinic", required=True, index=True)
    purchase_id = fields.Many2one("clinic.purchase", ondelete="set null")
    amount = fields.Float(required=True)
    status = fields.Selection([("draft","Draft"),("posted","Posted"),("paid","Paid")], default="draft", tracking=True)

    def action_post(self):
        for r in self:
            if r.status != "draft":
                raise UserError(_("Only Draft can be posted."))
            r.status = "posted"

    def action_paid(self):
        for r in self:
            if r.status != "posted":
                raise UserError(_("Only Posted can be marked as Paid."))
            r.status = "paid"
