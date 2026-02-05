# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError

class ClinicNotificationConfig(models.Model):
    _name = "clinic.notification.config"
    _description = "Notification Config"
    _inherit = ["mail.thread"]
    _order = "sequence asc, id asc"

    clinic_id = fields.Many2one("clinic.clinic", required=True, ondelete="cascade", index=True)
    name = fields.Char(required=True)
    sequence = fields.Integer(default=10)

    notification_type = fields.Selection([
        ("queue_called","Queue Called"),
        ("queue_repeat","Queue Repeat Call"),
        ("visit_finished","Visit Finished"),
        ("vaccine_followup","Vaccine Follow-up"),
    ], required=True, index=True)

    channel = fields.Selection([("web_push","Web Push")], default="web_push", required=True)
    active = fields.Boolean(default=True, tracking=True)

    repeat_enabled = fields.Boolean(default=False, tracking=True)
    repeat_interval_min = fields.Selection([("5","5"),("10","10"),("15","15")], default="10")
    override_silent = fields.Boolean(default=False, tracking=True,
        help="If enabled, this notification ignores user silent preferences. Manual Call should default to ON.")

    note = fields.Text()

    _sql_constraints = [
        ("uniq_type_per_clinic", "unique(clinic_id, notification_type, channel)", "Config already exists for this type/channel in this clinic."),
    ]

class ClinicNotificationLog(models.Model):
    _name = "clinic.notification.log"
    _description = "Notification Log"
    _order = "create_date desc"

    clinic_id = fields.Many2one("clinic.clinic", required=True, index=True)
    user_id = fields.Many2one("res.users", index=True)
    patient_id = fields.Many2one("clinic.patient", index=True)
    related_model = fields.Char()
    related_id = fields.Integer()

    notification_type = fields.Char(index=True)
    channel = fields.Char()
    override_silent = fields.Boolean()
    status = fields.Selection([("queued","Queued"),("sent","Sent"),("failed","Failed")], default="queued", index=True)
    message = fields.Char()

    error = fields.Text()

class ClinicNotificationService(models.AbstractModel):
    _name = "clinic.notification.service"
    _description = "Notification Service (Custom)"

    def send(self, clinic_id, notification_type, user_id=None, patient_id=None, message=None, related_model=None, related_id=None, is_manual=False):
        clinic = self.env["clinic.clinic"].browse(clinic_id)
        cfg = self.env["clinic.notification.config"].search([
            ("clinic_id","=",clinic_id),
            ("notification_type","=",notification_type),
            ("channel","=","web_push"),
            ("active","=",True),
        ], limit=1)
        if not cfg:
            return False

        # Rule: Manual call override silent should default ON (config)
        override = bool(cfg.override_silent) if is_manual else False

        log = self.env["clinic.notification.log"].create({
            "clinic_id": clinic_id,
            "user_id": user_id,
            "patient_id": patient_id,
            "related_model": related_model or "",
            "related_id": related_id or 0,
            "notification_type": notification_type,
            "channel": "web_push",
            "override_silent": override,
            "status": "sent",
            "message": message or "",
        })

        # For now, this is a stub (real web push is in module 4 notification engine integration).
        # We still log it for audit and operational transparency.
        if hasattr(self.env, "clinic_audit_log") or self.env.registry.get("clinic.audit.log"):
            try:
                self.env["clinic.audit.log"].log(
                    event="notification.sent",
                    model="clinic.notification.log",
                    res_id=log.id,
                    clinic_id=clinic_id,
                    reason="Notification emitted",
                    new_value={"type": notification_type, "override_silent": override},
                    metadata={"related_model": related_model, "related_id": related_id, "manual": is_manual},
                )
            except Exception:
                pass
        return log
