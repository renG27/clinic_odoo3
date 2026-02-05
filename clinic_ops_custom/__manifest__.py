# -*- coding: utf-8 -*-
{
    'name': 'Clinic Platform - Module 4 (Notification, Inventory & Finance) [Enterprise UX]',
    'version': '16.0.1.0.0',
    'summary': 'Custom operator-friendly ops: notification (web push config), simple inventory, procurement, invoices & lightweight approvals.',
    'author': 'Custom',
    'license': 'LGPL-3',
    'category': 'Services/Clinic',
    'depends': ['base', 'web', 'mail', 'website', 'clinic_core_custom', 'clinic_queue_custom', 'clinic_medical_custom'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/menu.xml',
        'views/settings_views.xml',
        'views/notification_views.xml',
        'views/product_views.xml',
        'views/stock_adjustment_views.xml',
        'views/purchase_views.xml',
        'views/invoice_views.xml',
        'views/approval_views.xml',
        'wizards/approval_wizard_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'clinic_ops_custom/static/src/scss/ops_backend.scss',
        ],
    },
    'installable': True,
    'application': False,
}
