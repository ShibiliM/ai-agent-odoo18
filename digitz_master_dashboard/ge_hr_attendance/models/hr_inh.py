from odoo import models, fields, api, _
from datetime import date, datetime, time, timedelta

from odoo.exceptions import ValidationError


class HrInh(models.Model):
    _inherit = 'res.company'

    set_time = fields.Float(string="Set Check-In Time", store=True,
                            help="Enter time in 24-hour format (e.g., 13.00 for 01:00 PM).")
    set_time_checkout = fields.Float(string="Set Check-out Time", store=True,
                                     help="Enter time in 24-hour format (e.g., 13.00 for 01:00 PM).")
    working_hours = fields.Float(
        string='Working Hrs',
        compute='_compute_working_hours',
        store=True
    )

    # @api.depends('set_time', 'set_time_checkout')
    # def _compute_working_hours(self):
    #     for rec in self:
    #         if rec.set_time and rec.set_time_checkout:
    #             # Convert decimal hours to hours and minutes
    #             planned_start_hour = int(rec.set_time)
    #             planned_start_minute = int((rec.set_time - planned_start_hour) * 60)
    #
    #             planned_end_hour = int(rec.set_time_checkout)
    #             planned_end_minute = int((rec.set_time_checkout - planned_end_hour) * 60)
    #
    #             # Convert planned start and end times into datetime objects
    #             planned_start_dt = datetime.combine(datetime.today(), time(planned_start_hour, planned_start_minute))
    #             planned_end_dt = datetime.combine(datetime.today(), time(planned_end_hour, planned_end_minute))
    #
    #             # Calculate the difference (total working hours)
    #             working_hours = (planned_end_dt - planned_start_dt).total_seconds() / 3600.0  # Convert to hours
    #
    #             rec.working_hours = working_hours
    #         else:
    #             rec.working_hours = 0.0

    @api.depends('set_time', 'set_time_checkout')
    def _compute_working_hours(self):
        for rec in self:
            if rec.set_time and rec.set_time_checkout:
                if rec.set_time < rec.set_time_checkout:
                    # Convert decimal hours to hours and minutes
                    planned_start_hour = int(rec.set_time)
                    planned_start_minute = round((rec.set_time % 1) * 100)  # Extract decimal as minutes (0.25 -> 25)

                    planned_end_hour = int(rec.set_time_checkout)
                    planned_end_minute = round((rec.set_time_checkout % 1) * 100)

                    # Convert planned start and end times into datetime objects
                    planned_start_dt = datetime.combine(datetime.today(),
                                                        time(planned_start_hour, planned_start_minute))
                    planned_end_dt = datetime.combine(datetime.today(), time(planned_end_hour, planned_end_minute))

                    # Calculate the difference (total working hours)
                    working_hours_demo = (
                                                 planned_end_dt - planned_start_dt).total_seconds() / 3600.0  # Convert to hours
                    working_hours_hour = int(working_hours_demo)
                    working_hours_minute = round((working_hours_demo % 1) * 60)
                    working_hours = working_hours_hour + working_hours_minute / 100

                    rec.working_hours = working_hours
                else:
                    rec.working_hours = 0.0
            else:
                rec.working_hours = 0.0


class HrAttendance(models.Model):
    _inherit = 'hr.attendance'

    check_in = fields.Datetime(string="Check In", default=fields.Datetime.now, tracking=True)
    check_out = fields.Datetime(string="Check Out", tracking=True)
    check_in_status = fields.Boolean(string="Check-in Status", tracking=True, compute="_compute_is_link_expired",
                                     store=True)
    check_in_store = fields.Datetime(string="Check In", default=fields.Datetime.now, required=True)

    set_time_formatted = fields.Char(
        string="Set Time (Formatted)",
        store=True
    )

    @api.depends('check_in')
    def _compute_is_link_expired(self):
        for record in self:
            specific_time = None
            company = record.employee_id.company_id

            # Calculate specific_time from set_time with validation
            if company and company.set_time:
                hours = int(company.set_time)
                minutes = int((company.set_time - hours) * 100)  # Treat fractional part as minutes
                # Validate hours and minutes
                if minutes >= 60:
                    raise ValidationError("Minutes cannot be greater than or equal to 60.")
                if hours >= 24:
                    raise ValidationError("Hours cannot be greater than or equal to 24.")

                # If validation passes, create specific_time
                specific_time = time(hour=hours, minute=minutes)  # Corrected 'Ascendingtime' to 'time'
            if record.check_in:
                # Adjust check-in time with timezone offset
                check_in_datetime = record.check_in
                adjusted_check_in_datetime = check_in_datetime + timedelta(hours=5, minutes=30)
                adjusted_check_in_time = adjusted_check_in_datetime.time()

                # Check if there’s an existing leave for this date
                existing_leaves = self.env['hr.leave'].search([
                    ('employee_id', '=', record.employee_id.id),
                    ('request_date_from', '<=', adjusted_check_in_datetime.date()),
                    ('request_date_to', '>=', adjusted_check_in_datetime.date()),
                    ('state', 'not in', ['refuse', 'cancel'])  # Ignore rejected or canceled leaves
                ])

                # If no leave exists and check-in time exceeds specific_time, create an unpaid leave
                if not existing_leaves and specific_time and adjusted_check_in_time > specific_time:
                    # leave_type = self.env['hr.leave.type'].search([('name', '=', 'Unpaid')], limit=1)
                    leave_type = self.env['hr.leave.type'].search([('name', '=', 'Late Check In')],
                                                                  limit=1)
                    if not leave_type:
                        leave_type = self.env['hr.leave.type'].create({
                            'name': 'Late Check In',
                            'leave_validation_type': 'no_validation',
                            'requires_allocation': 'no',
                            'company_id': company.id,
                            'request_unit': 'half_day'
                        })

                        # Create a new leave record for the late check-in (assuming half-day leave)
                    leave_vals = {
                        'employee_id': record.employee_id.id,
                        'holiday_status_id': leave_type.id,
                        'request_date_from': adjusted_check_in_datetime,
                        'request_date_to': adjusted_check_in_datetime + timedelta(hours=4),
                        'request_unit_half': True,
                        'number_of_hours_text': '4 Hours',
                        'name': 'Late Check-In',

                    }
                    self.env['hr.leave'].create(leave_vals)
                    record.check_in_status = True
                else:
                    # If there’s an existing leave or check-in is on time, allow check-in
                    record.check_in_status = True
            else:
                # No check-in provided
                record.check_in_status = False

            # Handle missing check-in and check-out case
            if not record.check_in and not record.check_out:
                record.check_in_status = False

    @api.model
    def create_overtime_records(self):
        """Create overtime records if worked_hours exceed company working_hours."""

        attendance_records = self.search([])  # Get all attendance records

        for attendance in attendance_records:
            employee = attendance.employee_id

            company = employee.company_id
            if not company:
                continue

            if not company.working_hours:
                continue

            if attendance.worked_hours > company.working_hours:
                # Calculate overtime
                overtime_total_hours = attendance.worked_hours - company.working_hours

                overtime_hours = int(overtime_total_hours)
                overtime_minutes = int((overtime_total_hours - overtime_hours) * 60)

                if overtime_hours >= 1:
                    # Check for existing record
                    existing_overtime = self.env['hr.attendance.overtime'].search([
                        ('employee_id', '=', employee.id),
                        ('date', '=', attendance.check_in.date())
                    ])

                    if existing_overtime:
                        print("  ⚠️ Overtime record already exists for this date. Skipping.")
                    else:
                        self.env['hr.attendance.overtime'].create({
                        'employee_id': employee.id,
                        'date': attendance.check_in.date(),
                        'duration': round(overtime_total_hours, 2),
                    })

    def set_full_day_leave(self):

        today_date = fields.Date.today()  # Odoo's date function for consistency
        current_date = datetime.now().date()

        # Fetch all attendance records
        attendance_records = self.env['hr.attendance'].search([])

        # Employees who have checked in today
        employees_with_checkin_today = set(
            record.employee_id.id for record in attendance_records if
            record.check_in and record.check_in.date() == current_date
        )

        # Get all employees
        all_employee_ids = set(self.env['hr.employee'].search([]).mapped('id'))
        employees_with_no_checkin_today = all_employee_ids - employees_with_checkin_today
        employees_with_no_checkin = self.env['hr.employee'].browse(employees_with_no_checkin_today)
        # Get company settings for checkout cutoff time
        company = self.env.company
        if not company.set_time_checkout:
            raise ValidationError("Set Check-out Time is not defined in Company settings.")

        hours = int(company.set_time_checkout)
        minutes = int((company.set_time_checkout - hours) * 100)

        # Validate time format
        if minutes >= 60 or hours >= 24:
            raise ValidationError("Invalid Check-out Time format in Company settings.")

        cutoff_time_for_no_checkin = time(hour=hours, minute=minutes)

        # Get current time adjusted to UTC+5:30
        current_time_utc_adjusted = (datetime.now() + timedelta(hours=5, minutes=30)).time()
        if current_time_utc_adjusted > cutoff_time_for_no_checkin:
            for employee_id in employees_with_no_checkin:
                workhours_types = self.env['resource.calendar'].search([])
                for rec in workhours_types:
                    if employee_id.resource_calendar_id.name == rec.name:
                        for records in rec.attendance_ids:
                            weekday_index = datetime.today().weekday()
                            if int(weekday_index) != int(records.dayofweek):
                                continue
                # Check if leave already exists
                existing_leave = self.env['hr.leave'].search([
                    ('employee_id', '=', employee_id.id),
                    ('date_from', '<=', today_date),
                    ('date_to', '>=', today_date),
                ])
                if existing_leave:
                    continue

                # Fetch existing leave type or create a new one
                leave_type = self.env['hr.leave.type'].search([('name', '=', 'Not Checking Before Cutoff')], limit=1)
                if not leave_type:
                    leave_type = self.env['hr.leave.type'].create({
                        'name': 'Not Checking Before Cutoff',
                        'leave_validation_type': 'no_validation',
                        'requires_allocation': 'no',
                        'company_id': company.id,
                    })

                # Create a full-day leave record
                leave = self.env['hr.leave'].with_context(force_company=company.id).create({
                    'name': 'No Check-in',
                    'holiday_status_id': leave_type.id,
                    'employee_id': employee_id.id,
                    'date_from': today_date,
                    'date_to': today_date,
                    'number_of_days': 1,
                })

        return True

    check_in_late = fields.Boolean(string="Checked in Late", compute="_compute_late_check_in", store=True)
    processed = fields.Boolean(
        string="Processed",
        default=False,
        help="Indicates if the late check-in has been acknowledged."
    )

    @api.depends('check_in')
    def _compute_late_check_in(self):
        for record in self:
            specific_time = None
            company = record.employee_id.company_id
            if company and company.set_time:
                # Validate set_time
                hours = int(company.set_time)
                minutes = int((company.set_time - hours) * 100)  # Treat fractional part as minutes

                # Validate hours and minutes
                if minutes >= 60:
                    raise ValidationError("Minutes cannot be greater than or equal to 60.")
                if hours >= 24:
                    raise ValidationError("Hours cannot be greater than or equal to 24.")

                # If validation passes, create specific_time
                specific_time = time(hour=hours, minute=minutes)
            if record.check_in:
                check_in_datetime = record.check_in
                adjusted_check_in_datetime = check_in_datetime + timedelta(hours=5, minutes=30)
                adjusted_check_in_time = adjusted_check_in_datetime.time()
                if specific_time and adjusted_check_in_time > specific_time:

                    record.check_in_late = True
                else:
                    record.check_in_late = False


            else:
                record.check_in_late = False

    @api.model
    def get_late_checkin_notification(self):
        """Fetches unprocessed late check-in notifications for the current user."""
        user = self.env.user
        employee = self.env['hr.employee'].search([('user_id', '=', user.id)], limit=1)
        if not employee:
            return []
        late_attendances = self.search([
            ('employee_id', '=', employee.id),
            ('check_in_late', '=', True),
            ('processed', '=', False)
        ])
        return [{
            'id': attendance.id,
            'employee': attendance.employee_id.name or '',
        } for attendance in late_attendances]

    def mark_as_processed(self):
        self.write({'processed': True})

    @api.model
    def attendance_reminder_attendance(self):
        current_date = datetime.now().date()
        start_date = current_date - timedelta(days=2)  # Past 2 days (inclusive)
        employees = self.env['hr.employee'].search([])  # All employees

        if not employees:
            return []

        late_attendance_info = []
        for employee in employees:
            late_checkin_count = 0
            late_attendances_for_employee = []

            for day in range(3):
                check_date = start_date + timedelta(days=day)
                attendances = self.env['hr.attendance'].search([
                    ('employee_id', '=', employee.id),
                    ('check_in', '>=', datetime.combine(check_date, time.min)),  # Start of day
                    ('check_in', '<=', datetime.combine(check_date, time.max)),
                    ('check_in_late', '=', True),

                ])

                late_checkin_count += len(attendances)
                late_attendances_for_employee.extend(attendances)

            if late_checkin_count >= 3:
                late_checkin_times = [attendance.check_in for attendance in late_attendances_for_employee]
                late_attendance_info.append({
                    'id': employee.id,
                    'employee': employee.name or '',
                    'late_checkin_times': late_checkin_times,
                })

        return late_attendance_info

    @api.model
    def user_in_groups(self):

        user = self.env.user
        is_admin = user.has_group('dgz_emp_feedback.hr_complimentary')
        is_user = not is_admin and user.has_group('dgz_emp_feedback.hr_complimentary_user'),

        return {
            'is_admin': is_admin,
            'is_user': is_user,
        }
