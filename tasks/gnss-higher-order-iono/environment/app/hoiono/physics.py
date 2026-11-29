"""Ionospheric delays along receiver-satellite links (README sections 3-6)."""


def compute(links, model):
    """Compute every README section 6 quantity for each link.

    links  dict of arrays from io.read_links
    model  dict from io.read_model

    Returns a list of dicts, one per link in input order, with the keys of
    io.OUTPUT_COLUMNS.
    """
    raise NotImplementedError("hoiono physics is not implemented yet")
