{
    'name': 'project task',

    'depends': ['project',
        'base', 'mail','dgz_project_default_task','hr_timesheet','analytic',

    ],
    'data': [
        'views/project_task_view.xml',
        'data/task_sequence.xml',
        # 'data/cron.xml',

    ],

}
