# ═══════════════════════════════════════════════════════════════
# FILE: braille_reader/src/resources/braille_map.py
# Braille Reader - Braille Character Mappings
# Cross-platform compatible (Windows 10 & Raspberry Pi OS)
# ═══════════════════════════════════════════════════════════════

"""
Braille Mapping Module
Contains complete Grade 1 Braille character mappings.

Braille Cell Structure:
    ┌───┬───┐
    │ 1 │ 4 │
    ├───┼───┤
    │ 2 │ 5 │
    ├───┼───┤
    │ 3 │ 6 │
    └───┴───┘

Each dot position is represented as:
- Dot 1: Top-left
- Dot 2: Middle-left
- Dot 3: Bottom-left
- Dot 4: Top-right
- Dot 5: Middle-right
- Dot 6: Bottom-right

Pattern representation: tuple of dot positions that are raised
Example: (1, 2, 4) means dots 1, 2, and 4 are raised
"""

from typing import Dict, Tuple, Optional, List


# Braille pattern to character mapping
# Key: Tuple of dot positions (sorted), Value: Character
BRAILLE_TO_CHAR: Dict[Tuple[int, ...], str] = {
    # Empty cell (space)
    (): " ",
    
    # Letters a-z
    (1,): "a",
    (1, 2): "b",
    (1, 4): "c",
    (1, 4, 5): "d",
    (1, 5): "e",
    (1, 2, 4): "f",
    (1, 2, 4, 5): "g",
    (1, 2, 5): "h",
    (2, 4): "i",
    (2, 4, 5): "j",
    (1, 3): "k",
    (1, 2, 3): "l",
    (1, 3, 4): "m",
    (1, 3, 4, 5): "n",
    (1, 3, 5): "o",
    (1, 2, 3, 4): "p",
    (1, 2, 3, 4, 5): "q",
    (1, 2, 3, 5): "r",
    (2, 3, 4): "s",
    (2, 3, 4, 5): "t",
    (1, 3, 6): "u",
    (1, 2, 3, 6): "v",
    (2, 4, 5, 6): "w",
    (1, 3, 4, 6): "x",
    (1, 3, 4, 5, 6): "y",
    (1, 3, 5, 6): "z",
    
    # Numbers (preceded by number indicator in Grade 1)
    # Using same patterns as a-j when number indicator is active
    
    # Punctuation
    (2,): ",",
    (2, 3): ";",
    (2, 5): ":",
    (2, 5, 6): ".",
    (2, 3, 5): "!",
    (2, 3, 6): "?",
    (3,): "'",
    (3, 5, 6): "-",
    
    # Special characters
    (4, 5, 6): "#",  # Number indicator
    (6,): "^",       # Capital indicator (next letter is capital)
    (3, 4, 5, 6): "/",
    (1, 2, 3, 4, 5, 6): "=",
    (2, 3, 5, 6): "(",
    (2, 3, 5, 6): ")",
    (5,): "@",       # Accent mark or emphasis
    (4,): "`",       # Accent
    (4, 5): "\"",    # Opening quote
    (4, 6): "_",     # Italic indicator
    (5, 6): ")",     # Closing parenthesis
}

# Character to Braille pattern mapping (reverse lookup)
CHAR_TO_BRAILLE: Dict[str, Tuple[int, ...]] = {
    char: pattern for pattern, char in BRAILLE_TO_CHAR.items()
}

# Number indicator pattern
NUMBER_INDICATOR: Tuple[int, ...] = (3, 4, 5, 6)

# Capital indicator pattern
CAPITAL_INDICATOR: Tuple[int, ...] = (6,)

# Number mappings (same as a-j, used after number indicator)
NUMBER_PATTERNS: Dict[Tuple[int, ...], str] = {
    (1,): "1",          # Same as 'a'
    (1, 2): "2",        # Same as 'b'
    (1, 4): "3",        # Same as 'c'
    (1, 4, 5): "4",     # Same as 'd'
    (1, 5): "5",        # Same as 'e'
    (1, 2, 4): "6",     # Same as 'f'
    (1, 2, 4, 5): "7",  # Same as 'g'
    (1, 2, 5): "8",     # Same as 'h'
    (2, 4): "9",        # Same as 'i'
    (2, 4, 5): "0",     # Same as 'j'
}

# Unicode Braille characters (for display purposes)
BRAILLE_UNICODE: Dict[Tuple[int, ...], str] = {
    (): "⠀",           # Blank
    (1,): "⠁",
    (2,): "⠂",
    (1, 2): "⠃",
    (3,): "⠄",
    (1, 3): "⠅",
    (2, 3): "⠆",
    (1, 2, 3): "⠇",
    (4,): "⠈",
    (1, 4): "⠉",
    (2, 4): "⠊",
    (1, 2, 4): "⠋",
    (3, 4): "⠌",
    (1, 3, 4): "⠍",
    (2, 3, 4): "⠎",
    (1, 2, 3, 4): "⠏",
    (5,): "⠐",
    (1, 5): "⠑",
    (2, 5): "⠒",
    (1, 2, 5): "⠓",
    (3, 5): "⠔",
    (1, 3, 5): "⠕",
    (2, 3, 5): "⠖",
    (1, 2, 3, 5): "⠗",
    (4, 5): "⠘",
    (1, 4, 5): "⠙",
    (2, 4, 5): "⠚",
    (1, 2, 4, 5): "⠛",
    (3, 4, 5): "⠜",
    (1, 3, 4, 5): "⠝",
    (2, 3, 4, 5): "⠞",
    (1, 2, 3, 4, 5): "⠟",
    (6,): "⠠",
    (1, 6): "⠡",
    (2, 6): "⠢",
    (1, 2, 6): "⠣",
    (3, 6): "⠤",
    (1, 3, 6): "⠥",
    (2, 3, 6): "⠦",
    (1, 2, 3, 6): "⠧",
    (4, 6): "⠨",
    (1, 4, 6): "⠩",
    (2, 4, 6): "⠪",
    (1, 2, 4, 6): "⠫",
    (3, 4, 6): "⠬",
    (1, 3, 4, 6): "⠭",
    (2, 3, 4, 6): "⠮",
    (1, 2, 3, 4, 6): "⠯",
    (5, 6): "⠰",
    (1, 5, 6): "⠱",
    (2, 5, 6): "⠲",
    (1, 2, 5, 6): "⠳",
    (3, 5, 6): "⠴",
    (1, 3, 5, 6): "⠵",
    (2, 3, 5, 6): "⠶",
    (1, 2, 3, 5, 6): "⠷",
    (4, 5, 6): "⠸",
    (1, 4, 5, 6): "⠹",
    (2, 4, 5, 6): "⠺",
    (1, 2, 4, 5, 6): "⠻",
    (3, 4, 5, 6): "⠼",
    (1, 3, 4, 5, 6): "⠽",
    (2, 3, 4, 5, 6): "⠾",
    (1, 2, 3, 4, 5, 6): "⠿",
}


class BrailleMapper:
    """
    Braille pattern mapper class.
    Handles conversion between Braille patterns and text characters.
    """
    
    def __init__(self):
        """Initialize the Braille mapper."""
        self.braille_to_char = BRAILLE_TO_CHAR.copy()
        self.char_to_braille = CHAR_TO_BRAILLE.copy()
        self.number_patterns = NUMBER_PATTERNS.copy()
        self.unicode_patterns = BRAILLE_UNICODE.copy()
    
    def pattern_to_char(self, pattern: Tuple[int, ...], 
                        is_number_mode: bool = False,
                        is_capital_mode: bool = False) -> str:
        """
        Convert a Braille pattern to its corresponding character.
        
        Args:
            pattern: Tuple of dot positions that are raised.
            is_number_mode: If True, interpret as number.
            is_capital_mode: If True, capitalize the result.
            
        Returns:
            The corresponding character or '?' if unknown.
        """
        # Normalize pattern to sorted tuple
        pattern = tuple(sorted(pattern))
        
        # Check for number mode
        if is_number_mode and pattern in self.number_patterns:
            return self.number_patterns[pattern]
        
        # Look up character
        char = self.braille_to_char.get(pattern, "?")
        
        # Apply capitalization
        if is_capital_mode and char.isalpha():
            char = char.upper()
        
        return char
    
    def char_to_pattern(self, char: str) -> Optional[Tuple[int, ...]]:
        """
        Convert a character to its Braille pattern.
        
        Args:
            char: The character to convert.
            
        Returns:
            Tuple of dot positions or None if not found.
        """
        char_lower = char.lower()
        return self.char_to_braille.get(char_lower)
    
    def pattern_to_unicode(self, pattern: Tuple[int, ...]) -> str:
        """
        Convert a Braille pattern to Unicode Braille character.
        
        Args:
            pattern: Tuple of dot positions.
            
        Returns:
            Unicode Braille character.
        """
        pattern = tuple(sorted(pattern))
        return self.unicode_patterns.get(pattern, "⠿")
    
    def is_number_indicator(self, pattern: Tuple[int, ...]) -> bool:
        """Check if pattern is the number indicator."""
        return tuple(sorted(pattern)) == NUMBER_INDICATOR
    
    def is_capital_indicator(self, pattern: Tuple[int, ...]) -> bool:
        """Check if pattern is the capital indicator."""
        return tuple(sorted(pattern)) == CAPITAL_INDICATOR
    
    def decode_patterns(self, patterns: List[Tuple[int, ...]]) -> str:
        """
        Decode a list of Braille patterns to text.
        
        Args:
            patterns: List of Braille patterns.
            
        Returns:
            Decoded text string.
        """
        result = []
        is_number_mode = False
        is_capital_mode = False
        
        for pattern in patterns:
            pattern = tuple(sorted(pattern))
            
            # Check for special indicators
            if self.is_number_indicator(pattern):
                is_number_mode = True
                continue
            
            if self.is_capital_indicator(pattern):
                is_capital_mode = True
                continue
            
            # Decode the pattern
            char = self.pattern_to_char(pattern, is_number_mode, is_capital_mode)
            result.append(char)
            
            # Reset modes after use
            if is_capital_mode:
                is_capital_mode = False
            
            # Number mode ends on space or letter
            if is_number_mode and (char == " " or char.isalpha()):
                is_number_mode = False
        
        return "".join(result)
    
    def get_pattern_description(self, pattern: Tuple[int, ...]) -> str:
        """
        Get a human-readable description of a Braille pattern.
        
        Args:
            pattern: Tuple of dot positions.
            
        Returns:
            Description string.
        """
        pattern = tuple(sorted(pattern))
        char = self.braille_to_char.get(pattern, "unknown")
        unicode_char = self.unicode_patterns.get(pattern, "?")
        dots = ", ".join(str(d) for d in pattern) if pattern else "none"
        
        return f"Pattern {unicode_char}: dots [{dots}] = '{char}'"


# Global mapper instance
_mapper_instance = None


def get_braille_mapper() -> BrailleMapper:
    """
    Get the global Braille mapper instance.
    
    Returns:
        BrailleMapper: The singleton mapper instance.
    """
    global _mapper_instance
    if _mapper_instance is None:
        _mapper_instance = BrailleMapper()
    return _mapper_instance


def test_braille_mapper() -> None:
    """Test the Braille mapper functionality."""
    mapper = get_braille_mapper()
    
    print("=" * 60)
    print("  BRAILLE MAPPER TEST")
    print("=" * 60)
    
    # Test individual patterns
    test_patterns = [
        (1,),           # a
        (1, 2),         # b
        (1, 4),         # c
        (1, 2, 5),      # h
        (1, 5),         # e
        (1, 2, 3),      # l
        (1, 3, 5),      # o
    ]
    
    print("\nPattern to Character test:")
    for pattern in test_patterns:
        desc = mapper.get_pattern_description(pattern)
        print(f"  {desc}")
    
    # Test decoding a word "hello"
    hello_patterns = [
        (1, 2, 5),      # h
        (1, 5),         # e
        (1, 2, 3),      # l
        (1, 2, 3),      # l
        (1, 3, 5),      # o
    ]
    
    decoded = mapper.decode_patterns(hello_patterns)
    print(f"\nDecoded 'hello' patterns: {decoded}")
    
    # Test with capital
    capital_hello = [
        (6,),           # capital indicator
        (1, 2, 5),      # H
        (1, 5),         # e
        (1, 2, 3),      # l
        (1, 2, 3),      # l
        (1, 3, 5),      # o
    ]
    
    decoded_capital = mapper.decode_patterns(capital_hello)
    print(f"Decoded 'Hello' patterns: {decoded_capital}")
    
    # Test numbers
    number_patterns = [
        (3, 4, 5, 6),   # number indicator
        (1,),           # 1
        (1, 2),         # 2
        (1, 4),         # 3
    ]
    
    decoded_numbers = mapper.decode_patterns(number_patterns)
    print(f"Decoded '123' patterns: {decoded_numbers}")
    
    print("\n" + "=" * 60)
    print("  Braille mapper test complete!")
    print("=" * 60)


if __name__ == "__main__":
    test_braille_mapper()

# ═══════════════════════════════════════════════════════════════
# END OF FILE: braille_reader/src/resources/braille_map.py
# ═══════════════════════════════════════════════════════════════