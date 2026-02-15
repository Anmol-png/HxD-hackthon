"""
Video Generator for Multi-Agent Narratives
Creates MP4 video from generated story
"""

import os
from PIL import Image, ImageDraw, ImageFont
import json
from typing import List, Dict, Any


class StoryVideoGenerator:
    """Generate video from story events"""
    
    def __init__(self, output_dir: str = "videos"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # Video settings
        self.width = 1920
        self.height = 1080
        self.fps = 1  # 1 frame per second (each event shows for 1 second)
        
        # Colors
        self.colors = {
            'background': (103, 126, 234),  # Purple gradient
            'card_bg': (255, 255, 255),
            'dialogue': (227, 242, 253),
            'action': (255, 243, 224),
            'narration': (243, 229, 245),
            'text': (51, 51, 51)
        }
    
    def generate_video(self, story_data: Dict[str, Any], filename: str = None) -> str:
        """Generate video from story data"""
        if filename is None:
            filename = f"story_{story_data['metadata']['title'].replace(' ', '_')}.mp4"
        
        output_path = os.path.join(self.output_dir, filename)
        
        # Try using moviepy (needs to be installed)
        try:
            from moviepy.editor import ImageSequenceClip
            
            # Generate frames
            frames = self._generate_frames(story_data)
            
            # Create video
            clip = ImageSequenceClip(frames, fps=self.fps)
            clip.write_videofile(output_path, codec='libx264', audio=False)
            
            return output_path
            
        except ImportError:
            print("MoviePy not installed. Generating image sequence instead.")
            return self._generate_image_sequence(story_data, filename)
    
    def _generate_frames(self, story_data: Dict[str, Any]) -> List[str]:
        """Generate individual frames for each event"""
        frames = []
        
        # Title frame
        title_frame = self._create_title_frame(story_data['metadata'])
        title_path = os.path.join(self.output_dir, 'frame_000_title.png')
        title_frame.save(title_path)
        frames.append(title_path)
        
        # Event frames
        for i, event in enumerate(story_data['events'], 1):
            frame = self._create_event_frame(event, i, len(story_data['events']))
            frame_path = os.path.join(self.output_dir, f'frame_{i:03d}.png')
            frame.save(frame_path)
            frames.append(frame_path)
        
        # Conclusion frame
        if story_data.get('conclusion'):
            conclusion_frame = self._create_conclusion_frame(story_data['conclusion'])
            conclusion_path = os.path.join(self.output_dir, 'frame_999_conclusion.png')
            conclusion_frame.save(conclusion_path)
            frames.append(conclusion_path)
        
        return frames
    
    def _create_title_frame(self, metadata: Dict) -> Image.Image:
        """Create opening title frame"""
        img = Image.new('RGB', (self.width, self.height), self.colors['background'])
        draw = ImageDraw.Draw(img)
        
        try:
            title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 80)
            subtitle_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 40)
        except:
            title_font = ImageFont.load_default()
            subtitle_font = ImageFont.load_default()
        
        # Title
        title = metadata.get('title', 'Untitled Story')
        title_bbox = draw.textbbox((0, 0), title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        draw.text(((self.width - title_width) // 2, 400), title, fill=(255, 255, 255), font=title_font)
        
        # Description
        desc = metadata.get('description', '')
        if len(desc) > 100:
            desc = desc[:100] + "..."
        desc_bbox = draw.textbbox((0, 0), desc, font=subtitle_font)
        desc_width = desc_bbox[2] - desc_bbox[0]
        draw.text(((self.width - desc_width) // 2, 550), desc, fill=(255, 255, 255), font=subtitle_font)
        
        return img
    
    def _create_event_frame(self, event: Dict, event_num: int, total_events: int) -> Image.Image:
        """Create frame for a single event"""
        # Background
        img = Image.new('RGB', (self.width, self.height), self.colors['background'])
        draw = ImageDraw.Draw(img)
        
        try:
            header_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 50)
            content_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 35)
            small_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 25)
        except:
            header_font = ImageFont.load_default()
            content_font = ImageFont.load_default()
            small_font = ImageFont.load_default()
        
        # Event type indicator
        event_type = event.get('type', 'dialogue')
        type_icons = {'dialogue': '💬', 'action': '⚡', 'narration': '📖'}
        icon = type_icons.get(event_type, '💬')
        
        # Card background
        card_y = 200
        card_height = 700
        card_color = self.colors.get(event_type, self.colors['card_bg'])
        draw.rectangle([100, card_y, self.width - 100, card_y + card_height], fill=card_color, outline=self.colors['text'], width=3)
        
        # Turn indicator
        turn_text = f"Turn {event.get('turn', 0)} / {total_events}"
        draw.text((120, 120), turn_text, fill=(255, 255, 255), font=small_font)
        
        # Speaker/Actor
        speaker = event.get('speaker', 'Narrator')
        speaker_text = f"{icon} {speaker}"
        draw.text((120, card_y + 30), speaker_text, fill=self.colors['text'], font=header_font)
        
        # Content (wrapped)
        content = event.get('content', '')
        wrapped_content = self._wrap_text(content, content_font, self.width - 300)
        
        y_offset = card_y + 120
        for line in wrapped_content:
            draw.text((120, y_offset), line, fill=self.colors['text'], font=content_font)
            y_offset += 50
        
        return img
    
    def _create_conclusion_frame(self, conclusion: Dict) -> Image.Image:
        """Create conclusion frame"""
        img = Image.new('RGB', (self.width, self.height), self.colors['background'])
        draw = ImageDraw.Draw(img)
        
        try:
            title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 60)
            content_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 40)
        except:
            title_font = ImageFont.load_default()
            content_font = ImageFont.load_default()
        
        # Title
        title = "🎬 Story Concluded"
        title_bbox = draw.textbbox((0, 0), title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        draw.text(((self.width - title_width) // 2, 400), title, fill=(255, 255, 255), font=title_font)
        
        # Reason
        reason = conclusion.get('reason', 'Story ended')
        wrapped_reason = self._wrap_text(reason, content_font, self.width - 400)
        
        y_offset = 520
        for line in wrapped_reason:
            line_bbox = draw.textbbox((0, 0), line, font=content_font)
            line_width = line_bbox[2] - line_bbox[0]
            draw.text(((self.width - line_width) // 2, y_offset), line, fill=(255, 255, 255), font=content_font)
            y_offset += 55
        
        return img
    
    def _wrap_text(self, text: str, font, max_width: int) -> List[str]:
        """Wrap text to fit within max_width"""
        words = text.split()
        lines = []
        current_line = []
        
        draw = ImageDraw.Draw(Image.new('RGB', (1, 1)))
        
        for word in words:
            test_line = ' '.join(current_line + [word])
            bbox = draw.textbbox((0, 0), test_line, font=font)
            width = bbox[2] - bbox[0]
            
            if width <= max_width:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return lines[:15]  # Limit to 15 lines
    
    def _generate_image_sequence(self, story_data: Dict[str, Any], filename: str) -> str:
        """Fallback: Generate image sequence instead of video"""
        frames = self._generate_frames(story_data)
        
        # Create info file
        info_path = os.path.join(self.output_dir, 'frames_info.txt')
        with open(info_path, 'w') as f:
            f.write(f"Story: {story_data['metadata']['title']}\n")
            f.write(f"Total frames: {len(frames)}\n")
            f.write(f"Frames saved in: {self.output_dir}\n\n")
            f.write("To create video, install moviepy:\n")
            f.write("pip install moviepy\n")
        
        return info_path


def generate_story_video(story_output_path: str, output_filename: str = None) -> str:
    """
    Main function to generate video from story JSON
    
    Args:
        story_output_path: Path to story_output.json
        output_filename: Optional custom filename for video
    
    Returns:
        Path to generated video or info file
    """
    # Load story data
    with open(story_output_path, 'r') as f:
        story_data = json.load(f)
    
    # Generate video
    generator = StoryVideoGenerator()
    output_path = generator.generate_video(story_data, output_filename)
    
    return output_path


if __name__ == "__main__":
    # Test
    import sys
    if len(sys.argv) > 1:
        story_path = sys.argv[1]
        output = generate_story_video(story_path)
        print(f"Video generated: {output}")
    else:
        print("Usage: python video_generator.py <story_output.json>")