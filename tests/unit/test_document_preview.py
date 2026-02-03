"""Comprehensive tests for DocumentPreview widget."""

import pytest
from textual.app import App, ComposeResult
from textual.widgets import Markdown, Static

from startup.widgets.document_preview import DocumentPreview

pytestmark = pytest.mark.unit


class PreviewTestApp(App):
    """Test app for DocumentPreview."""
    
    def compose(self) -> ComposeResult:
        yield DocumentPreview(title="Test Preview")


class TestDocumentPreviewInitialization:
    """Tests for DocumentPreview initialization."""
    
    @pytest.mark.asyncio
    async def test_initial_state_empty(self):
        """Test DocumentPreview initializes with empty state."""
        app = PreviewTestApp()
        async with app.run_test() as pilot:
            preview = app.query_one(DocumentPreview)
            
            assert preview._title == "Test Preview"
            assert preview._content == ""
            
            # Check title is displayed
            title_widget = preview.query_one(".preview-title", Static)
            assert title_widget is not None
    
    @pytest.mark.asyncio
    async def test_initial_empty_message_shown(self):
        """Test that empty message is shown initially."""
        app = PreviewTestApp()
        async with app.run_test() as pilot:
            preview = app.query_one(DocumentPreview)
            
            # Check empty placeholder exists
            container = preview.query_one(".preview-content")
            children = list(container.children)
            
            assert len(children) == 1
            assert isinstance(children[0], Static)


class TestDocumentPreviewContentUpdate:
    """Tests for updating document preview content."""
    
    @pytest.mark.asyncio
    async def test_update_content_with_markdown(self):
        """Test updating preview with markdown content."""
        app = PreviewTestApp()
        async with app.run_test() as pilot:
            preview = app.query_one(DocumentPreview)
            
            markdown_content = "# Title\\n\\nThis is **bold** text."
            preview.update_content(markdown_content)
            await pilot.pause()
            
            assert preview._content == markdown_content
            
            # Check Markdown widget is rendered
            container = preview.query_one(".preview-content")
            markdown_widgets = container.query(Markdown)
            assert len(markdown_widgets) == 1
    
    @pytest.mark.asyncio
    async def test_update_content_multiple_times(self):
        """Test updating content multiple times doesn't cause errors."""
        app = PreviewTestApp()
        async with app.run_test() as pilot:
            preview = app.query_one(DocumentPreview)
            
            # Update multiple times
            for i in range(5):
                content = f"# Version {i}\\n\\nContent {i}"
                preview.update_content(content)
                await pilot.pause()
            
            # Should have latest content
            assert "Version 4" in preview._content
            
            # Should only have one child (no duplicate IDs)
            container = preview.query_one(".preview-content")
            assert len(list(container.children)) == 1
    
    @pytest.mark.asyncio
    async def test_update_content_to_empty(self):
        """Test updating to empty content shows placeholder."""
        app = PreviewTestApp()
        async with app.run_test() as pilot:
            preview = app.query_one(DocumentPreview)
            
            # First add content
            preview.update_content("# Some content")
            await pilot.pause()
            
            # Then clear it
            preview.update_content("")
            await pilot.pause()
            
            assert preview._content == ""
            
            # Should show empty message
            container = preview.query_one(".preview-content")
            children = list(container.children)
            assert len(children) == 1
            assert isinstance(children[0], Static)
    
    @pytest.mark.asyncio
    async def test_update_content_with_long_markdown(self):
        """Test updating with very long markdown content."""
        app = PreviewTestApp()
        async with app.run_test() as pilot:
            preview = app.query_one(DocumentPreview)
            
            # Create long content
            sections = []
            for i in range(20):
                sections.append(f"## Section {i}")
                sections.append("\\n")
                sections.append("Lorem ipsum " * 50)
                sections.append("\\n\\n")
            
            long_content = "".join(sections)
            preview.update_content(long_content)
            await pilot.pause()
            
            assert len(preview._content) > 1000
            
            # Should render without errors
            container = preview.query_one(".preview-content")
            assert len(list(container.children)) == 1


class TestDocumentPreviewTitleUpdate:
    """Tests for updating document preview title."""
    
    @pytest.mark.asyncio
    async def test_update_title(self):
        """Test updating preview title."""
        app = PreviewTestApp()
        async with app.run_test() as pilot:
            preview = app.query_one(DocumentPreview)
            
            new_title = "Updated Title"
            preview.update_title(new_title)
            await pilot.pause()
            
            assert preview._title == new_title
            
            # Check title widget is updated
            title_widget = preview.query_one(".preview-title", Static)
            # Note: We can't easily check the rendered text, but we verified no errors


class TestDocumentPreviewWithPRDContent:
    """Tests for DocumentPreview with PRD-specific content."""
    
    @pytest.mark.asyncio
    async def test_preview_prd_document(self):
        """Test previewing a PRD document."""
        from startup.models import PRDDocument
        
        app = PreviewTestApp()
        async with app.run_test() as pilot:
            preview = app.query_one(DocumentPreview)
            
            prd = PRDDocument(
                title="Test PRD",
                executive_summary="Executive summary here",
                problem_statement="Problem statement here",
                goals_objectives="Goals here"
            )
            
            preview.update_content(prd.to_markdown())
            await pilot.pause()
            
            # Should contain PRD sections
            assert "Test PRD" in preview._content
            assert "Executive Summary" in preview._content
            assert "Problem Statement" in preview._content


class TestDocumentPreviewWithTDDContent:
    """Tests for DocumentPreview with TDD-specific content."""
    
    @pytest.mark.asyncio
    async def test_preview_tdd_document(self):
        """Test previewing a TDD document."""
        from startup.models import TDDDocument
        
        app = PreviewTestApp()
        async with app.run_test() as pilot:
            preview = app.query_one(DocumentPreview)
            
            tdd = TDDDocument(
                title="Test TDD",
                overview="Technical overview here",
                system_architecture="Architecture here",
                api_design="API design here"
            )
            
            preview.update_content(tdd.to_markdown())
            await pilot.pause()
            
            # Should contain TDD sections
            assert "Test TDD" in preview._content
            assert "Overview" in preview._content
            assert "System Architecture" in preview._content


class TestDocumentPreviewEdgeCases:
    """Tests for edge cases in DocumentPreview."""
    
    @pytest.mark.asyncio
    async def test_update_content_with_special_characters(self):
        """Test content with special characters."""
        app = PreviewTestApp()
        async with app.run_test() as pilot:
            preview = app.query_one(DocumentPreview)
            
            special_content = "# Special chars: <>&\\n\\n**Bold** and *italic*"
            preview.update_content(special_content)
            await pilot.pause()
            
            assert preview._content == special_content
    
    @pytest.mark.asyncio
    async def test_rapid_updates(self):
        """Test rapid successive updates."""
        app = PreviewTestApp()
        async with app.run_test() as pilot:
            preview = app.query_one(DocumentPreview)
            
            # Rapidly update without pausing
            for i in range(10):
                preview.update_content(f"Content {i}")
            
            await pilot.pause()
            
            # Should have final content
            assert "Content 9" in preview._content
            
            # Should have only one child widget
            container = preview.query_one(".preview-content")
            assert len(list(container.children)) == 1
