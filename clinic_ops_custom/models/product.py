# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

class ClinicProduct(models.Model):
    _name = "clinic.product"
    _description = "Clinic Product (Medicine & Supplies)"
    _inherit = ["mail.thread"]
    _order = "name asc"

    clinic_id = fields.Many2one("clinic.clinic", required=True, ondelete="cascade", index=True)
    name = fields.Char(required=True, index=True)
    product_type = fields.Selection([("obat","Obat"),("alat","Alat"),("bmhp","BMHP")], required=True, default="obat")
    uom = fields.Selection([("pcs","pcs"),("box","box"),("bottle","bottle"),("strip","strip")], default="pcs", required=True)
    active = fields.Boolean(default=True)

    track_batch = fields.Boolean(default=False)
    track_expiry = fields.Boolean(default=False)

    stock_qty = fields.Float(default=0.0, tracking=True, readonly=True)

    note = fields.Text()

    @api.constrains("stock_qty")
    def _check_qty(self):
        for r in self:
            if r.stock_qty < 0:
                raise ValidationError(_("Stock cannot be negative."))

    def _apply_qty_delta(self, qty_delta, reason=None, metadata=None):
        for p in self:
            new_qty = p.stock_qty + float(qty_delta or 0.0)
            if new_qty < 0:
                raise ValidationError(_("Not enough stock for %s.") % p.name)
            p.write({"stock_qty": new_qty})
            try:
                self.env["clinic.audit.log"].log(
                    event="stock.change",
                    model="clinic.product",
                    res_id=p.id,
                    clinic_id=p.clinic_id.id,
                    reason=reason or "Stock change",
                    new_value={"stock_qty": new_qty},
                    metadata=metadata or {},
                )
            except Exception:
                pass
