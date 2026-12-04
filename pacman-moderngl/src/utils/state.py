"""Global game state flags (pause, reset, win, loss, cutscene)."""


class StateHandler:
    """Centralized flag container for round lifecycle transitions."""

    pause_flag: bool = False
    reset_flag: bool = False
    win_flag: bool = False
    lose_flag: bool = False
    cutscene_flag: bool = False

    def should_reset(self) -> None:
        """Request a round reset on the next main-loop iteration."""
        self.reset_flag = True

    def should_pause(self) -> None:
        """Toggle pause state."""
        self.pause_flag = not self.pause_flag

    def should_win(self) -> None:
        """Mark the current round as won."""
        self.win_flag = True

    def should_lose(self) -> None:
        """Mark the current round as lost."""
        self.lose_flag = True

    def reset(self) -> None:
        """Clear all round flags back to their initial playing state."""
        self.pause_flag = False
        self.reset_flag = False
        self.win_flag = False
        self.lose_flag = False
        self.cutscene_flag = False


# Global singleton instance
STATE_HANDLER = StateHandler()
