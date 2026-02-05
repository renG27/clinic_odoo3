# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

class ClinicOpsSettings(models.Model):
    _name = "clinic.ops.settings"
    _description = "Clinic Ops Settings"
    _inherit = ["mail.thread"]
    _rec_name = "clinic_id"

    clinic_id = fields.Many2one("clinic.clinic", required=True, ondelete="cascade", index=True)
    currency = fields.Selection([("IDR","IDR"),("USD","USD")], default="IDR", required=True)
    approval_purchase_threshold = fields.Monetary(currency_field="currency_id", default=0.0, tracking=True)
    approval_adjustment_required = fields.Boolean(default=True, tracking=True)

    currency_id = fields.Many2one("res.currency", compute="_compute_currency", store=False)

    @api.depends("currency")
    def _compute_currency(self):
        for r in self:
            r.currency_id = self.env["res.currency"].search([("name","=",r.currency or "IDR")], limit=1) or self.env.company.currency_id

    _sql_constraints = [
        ("uniq_settings_per_clinic", "unique(clinic_id)", "Settings already exist for this clinic."),
    ]

    @api.constrains("approval_purchase_threshold")
    def _check_threshold(self):
        for r in self:
            if r.approval_purchase_threshold < 0:
                raise ValidationError(_("Threshold cannot be negative."))
