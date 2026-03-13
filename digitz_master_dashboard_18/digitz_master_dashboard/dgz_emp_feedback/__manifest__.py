{
    'name':'Employee Feedback',
    'version': '16.0.1',
    'author': 'Digitz/vismaya',
    'summary': "",
    'depends':['base','hr','project','employee_dgz','hr_holidays'],

    'data':[
        'security/ir.model.access.csv',
        'security/security.xml',
        'report/feedback_report.xml',
        'report/feedback_report_template.xml',
        'views/emp_feedback.xml',
        'views/complimentry_leave.xml',
    ]
}