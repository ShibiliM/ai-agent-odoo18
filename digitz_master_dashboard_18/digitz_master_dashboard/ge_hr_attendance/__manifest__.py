{
    'name': "GE attendance page",
    'version': '18.0.1.0',
    'summary': """""",
    'description': """.""",
    'license': 'LGPL-3',
    'website': "",
    'author': 'Rishma',
    'category': 'Tools',
    'depends': ['hr_attendance', 'mail', 'hr_holidays','web','dgz_emp_feedback','base','hr','resource'],
    'data': [

        'views/hr_inh.xml',
        'data/cron.xml',
        'data/email_template.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'ge_hr_attendance/static/src/js/systray.js',
            'ge_hr_attendance/static/src/xml/systray.xml',
            'ge_hr_attendance/static/src/css/style.css',
            'ge_hr_attendance/static/src/js/warning.js',
            'ge_hr_attendance/static/src/xml/warning.xml',
        ],
    },

    'sequence': 1,
    "application": True,
    "installable": True
}
