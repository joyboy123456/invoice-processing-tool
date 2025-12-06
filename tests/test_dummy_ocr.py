from pipeline.ocr import DummyOCR


class TestDummyOCR:
    """Tests for the Dummy OCR multi-file/multi-page behavior."""

    def test_single_file_single_page(self):
        ocr = DummyOCR()
        files = {
            "doc1.txt": ["Page 1 content"],
        }

        pages = ocr.run(files)

        assert len(pages) == 1
        assert pages[0].file_name == "doc1.txt"
        assert pages[0].page_number == 1
        assert pages[0].text == "Page 1 content"

    def test_single_file_multiple_pages(self):
        ocr = DummyOCR()
        files = {
            "doc1.txt": [
                "First page content",
                "Second page content",
                "Third page content",
            ],
        }

        pages = ocr.run(files)

        assert len(pages) == 3
        assert pages[0].page_number == 1
        assert pages[0].text == "First page content"
        assert pages[1].page_number == 2
        assert pages[1].text == "Second page content"
        assert pages[2].page_number == 3
        assert pages[2].text == "Third page content"

    def test_multiple_files_single_page_each(self):
        ocr = DummyOCR()
        files = {
            "doc1.txt": ["Content from doc1"],
            "doc2.txt": ["Content from doc2"],
            "doc3.txt": ["Content from doc3"],
        }

        pages = ocr.run(files)

        assert len(pages) == 3
        file_names = {page.file_name for page in pages}
        assert file_names == {"doc1.txt", "doc2.txt", "doc3.txt"}
        for page in pages:
            assert page.page_number == 1

    def test_multiple_files_multiple_pages(self):
        ocr = DummyOCR()
        files = {
            "doc1.txt": ["Doc1 Page1", "Doc1 Page2"],
            "doc2.txt": ["Doc2 Page1", "Doc2 Page2", "Doc2 Page3"],
        }

        pages = ocr.run(files)

        assert len(pages) == 5

        doc1_pages = [p for p in pages if p.file_name == "doc1.txt"]
        doc2_pages = [p for p in pages if p.file_name == "doc2.txt"]

        assert len(doc1_pages) == 2
        assert len(doc2_pages) == 3

        assert doc1_pages[0].page_number == 1
        assert doc1_pages[1].page_number == 2

        assert doc2_pages[0].page_number == 1
        assert doc2_pages[1].page_number == 2
        assert doc2_pages[2].page_number == 3

    def test_trims_whitespace(self):
        ocr = DummyOCR()
        files = {
            "doc1.txt": [
                "  Content with leading spaces  ",
                "\n\nContent with newlines\n\n",
                "\tTabbed content\t",
            ],
        }

        pages = ocr.run(files)

        assert pages[0].text == "Content with leading spaces"
        assert pages[1].text == "Content with newlines"
        assert pages[2].text == "Tabbed content"

    def test_empty_file_list(self):
        ocr = DummyOCR()
        files = {}

        pages = ocr.run(files)

        assert len(pages) == 0
