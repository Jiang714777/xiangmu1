def search_titles(titles, query):
    """Return matching titles in their original order."""
    return [title for title in titles if query in title]
