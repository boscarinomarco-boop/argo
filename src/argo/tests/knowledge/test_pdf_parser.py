from argo.knowledge.parsers.pdf_parser import PdfParser


def test_parser_class_exists():
    parser = PdfParser()
    assert parser is not None
