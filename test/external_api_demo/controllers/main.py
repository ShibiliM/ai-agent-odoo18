from odoo import http
from odoo.http import request, Response
import json

class BookApiController(http.Controller):

    # GET - List all books
    @http.route('/api/books', type='http', auth='public', methods=['GET'], csrf=False, cors="*")
    def get_books(self, **kwargs):
        books = request.env['demo.book'].sudo().search_read([], ['id', 'name', 'author', 'price'])
        return Response(json.dumps(books), content_type='application/json', status=200)

    # POST - Create a new book
    @http.route('/api/books', type='json', auth='user', methods=['POST'], csrf=False)
    def create_book(self, **post):
        new_book = request.env['demo.book'].sudo().create(post)
        return {'id': new_book.id, 'message': 'Book created successfully'}

    # PUT - Update a book
    @http.route('/api/books/<int:book_id>', type='json', auth='user', methods=['PUT'], csrf=False)
    def update_book(self, book_id, **post):
        book = request.env['demo.book'].sudo().browse(book_id)
        if not book.exists():
            return {'error': 'Book not found'}
        book.write(post)
        return {'message': 'Book updated successfully'}

    # DELETE - Delete a book
    @http.route('/api/books/<int:book_id>', type='http', auth='user', methods=['DELETE'], csrf=False, cors="*")
    def delete_book(self, book_id):
        book = request.env['demo.book'].sudo().browse(book_id)
        if not book.exists():
            return Response(json.dumps({'error': 'Not found'}), content_type='application/json', status=404)
        book.unlink()
        return Response(json.dumps({'message': 'Deleted successfully'}), content_type='application/json', status=200)
