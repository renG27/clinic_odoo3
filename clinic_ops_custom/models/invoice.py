# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError

class ClinicInvoice(models.Model):
    _name = "clinic.invoice"
    _description = "Invoice (Custom Simple)"
    _inherit = ["mail.thread"]
    _order = "create_date desc"

    clinic_id = fields.Many2one("clinic.clinic", required=True, index=True)
    name = fields.Char(default=lambda self: _("Invoice"), required=True)
    visit_id = fields.Many2one("clinic.visit", ondelete="set null")
    patient_id = fields.Many2one("clinic.patient", ondelete="set null")
    status = fields.Selection([("draft","Draft"),("posted","Posted"),("paid","Paid")], default="draft", tracking=True)

    line_ids = fields.One2many("clinic.invoice.line", "invoice_id", string="Items")
    total = fields.Float(compute="_compute_total", store=True)

    @api.depends("line_ids.subtotal")
    def _compute_total(self):
        for r in self:
            r.total = sum(r.line_ids.mapped("subtotal"))

    def action_post(self):
        for r in self:
            if r.status != "draft":
                raise UserError(_("Only Draft can be posted."))
            r.status = "posted"

    def action_paid(self):
        for r in self:
            if r.status != "posted":
                raise UserError(_("Only Posted can be paid."))
            r.status = "paid"

    @api.model
    def create_from_visit(self, visit_id):
        v = self.env["clinic.visit"].browse(visit_id)
        if not v:
            raise UserError(_("Visit not found."))
        if v.status not in ("finished","locked"):
            raise UserError(_("Invoice can only be created after visit is finished."))
        inv = self.create({
            "clinic_id": v.clinic_id.id,
            "visit_id": v.id,
            "patient_id": v.patient_id.id,
            "name": _("Invoice for Visit %s") % (v.id,),
        })
        try:
            self.env["clinic.audit.log"].log(event="invoice.created", model="clinic.invoice", res_id=inv.id, clinic_id=inv.clinic_id.id,
                                             reason="Invoice created from visit", metadata={"visit_id": v.id})
        except Exception:
            pass
        return inv

class ClinicInvoiceLine(models.Model):
    _name = "clinic.invoice.line"
    _description = "Invoice Line"

    invoice_id = fields.Many2one("clinic.invoice", required=True, ondelete="cascade")
    name = fields.Char(required=True)
    qty = fields.Float(default=1.0, required=True)
    price_unit = fields.Float(default=0.0, required=True)
    subtotal = fields.Float(compute="_compute_subtotal", store=True)

    @api.depends("qty","price_unit")
    def _compute_subtotal(self):
        for r in self:
            r.subtotal = float(r.qty or 0.0) * float(r.price_unit or 0.0)
