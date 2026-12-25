class ToolError(Exception):
  """base exception for all tool-reltated failours"""



class AuthenticationError(ToolError):
  """raising whne google oauth credentials are missing or invalid"""




class GoogleAPIError(ToolError):
  """raised when a google apis call fails like ratelimits , network error , bad req"""



class InvalidToolInputError(ToolError):
  """raised when a tool rejects its own input before calling any external API —
  e.g. an invented/malformed message_id or event_id. Distinct from GoogleAPIError,
  which is only for failures of an actual call to Google."""