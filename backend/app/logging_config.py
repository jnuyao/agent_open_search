import logging
import sys

def setup_logging():
    """
    Configures the root logger for the application to provide
    structured and detailed log output.
    """
    # Define the logging format
    log_format = "%(asctime)s - %(levelname)s - [%(name)s] - %(message)s"
    
    # Get the root logger
    root_logger = logging.getLogger()
    
    # Set the logging level (e.g., INFO, DEBUG)
    root_logger.setLevel(logging.INFO)
    
    # Avoid adding duplicate handlers if this function is called multiple times
    if not root_logger.handlers:
        # Create a handler to output logs to the console (standard output)
        stream_handler = logging.StreamHandler(sys.stdout)
        
        # Create a formatter and set it for the handler
        formatter = logging.Formatter(log_format)
        stream_handler.setFormatter(formatter)
        
        # Add the handler to the root logger
        root_logger.addHandler(stream_handler)

# Call the setup function when this module is imported
setup_logging()