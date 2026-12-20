
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from src.tools.base import BaseTool
from src.tools.exceptions import ToolInputValidationError
from src.tools.schemas import DateTimeInput, ToolCategory


class DateTimeTool(BaseTool):
    tool_id = "datetime"
    name = "Date and Time"
    description = (
        "Get the current date and time in a specified "
        "IANA timezone, such as UTC or Asia/Kolkata."
    )
    category = ToolCategory.INFORMATION
    input_schema = DateTimeInput

    async def execute(self, arguments):
        validated = self.validate_arguments(arguments)

        timezone_name = validated["timezone_name"]

        try:
            zone = ZoneInfo(timezone_name)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ToolInputValidationError(
                "Unknown or unsupported timezone."
            ) from exc

        current_time = datetime.now(timezone.utc).astimezone(zone)

        return {
            "timezone": timezone_name,
            "datetime": current_time.isoformat(),
            "date": current_time.date().isoformat(),
            "time": current_time.strftime("%H:%M:%S"),
        }
