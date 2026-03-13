from odoo import models, fields

class Book(models.Model):
    _name = 'demo.book'
    _description = 'Demo Book'

    name = fields.Char(string='Title', required=True)
    author = fields.Char(string='Author')
    price = fields.Float(string='Price')
