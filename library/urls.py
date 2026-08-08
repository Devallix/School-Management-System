"""URL configuration for the library application."""

from django.urls import path

from . import views

app_name = "library"

urlpatterns = [
    path("", views.LibraryIndexView.as_view(), name="index"),
    path("catalogue/", views.CatalogueListView.as_view(), name="catalogue"),
    path("catalogue/export/", views.catalogue_export, name="catalogue_export"),
    path("books/add/", views.BookCreateView.as_view(), name="book_add"),
    path("books/<int:pk>/", views.BookDetailView.as_view(), name="book_detail"),
    path("books/<int:pk>/edit/", views.BookUpdateView.as_view(), name="book_edit"),
    path("books/<int:pk>/toggle/", views.BookToggleView.as_view(), name="book_toggle"),
    path("categories/", views.BookCategoryListView.as_view(), name="category_list"),
    path("categories/add/", views.BookCategoryCreateView.as_view(), name="category_add"),
    path("categories/<int:pk>/edit/", views.BookCategoryUpdateView.as_view(), name="category_edit"),
    path("categories/<int:pk>/toggle/", views.BookCategoryToggleView.as_view(), name="category_toggle"),
    path("authors/", views.AuthorListView.as_view(), name="author_list"),
    path("authors/add/", views.AuthorCreateView.as_view(), name="author_add"),
    path("authors/<int:pk>/edit/", views.AuthorUpdateView.as_view(), name="author_edit"),
    path("authors/<int:pk>/toggle/", views.AuthorToggleView.as_view(), name="author_toggle"),
    path("publishers/", views.PublisherListView.as_view(), name="publisher_list"),
    path("publishers/add/", views.PublisherCreateView.as_view(), name="publisher_add"),
    path("publishers/<int:pk>/edit/", views.PublisherUpdateView.as_view(), name="publisher_edit"),
    path("publishers/<int:pk>/toggle/", views.PublisherToggleView.as_view(), name="publisher_toggle"),
    path("inventory/", views.InventoryListView.as_view(), name="inventory_list"),
    path("inventory/add/", views.inventory_add, name="inventory_add"),
    path("members/", views.MemberListView.as_view(), name="member_list"),
    path("members/add/", views.member_add, name="member_add"),
    path("members/<int:pk>/", views.MemberDetailView.as_view(), name="member_detail"),
    path("members/<int:pk>/toggle/", views.MemberToggleView.as_view(), name="member_toggle"),
    path("issues/", views.IssueListView.as_view(), name="issue_list"),
    path("issues/export/", views.issues_export, name="issues_export"),
    path("issues/add/", views.issue_add, name="issue_add"),
    path("issues/<int:pk>/return/", views.issue_return, name="issue_return"),
    path("fines/", views.FineListView.as_view(), name="fine_list"),
    path("fines/<int:pk>/pay/", views.fine_pay, name="fine_pay"),
]
