# Contributing to Instagram Outreach Automation Tool

Thank you for your interest in contributing to this project! We welcome contributions from the community to make this tool better.

## Code of Conduct

By participating in this project, you agree to:
- Be respectful and inclusive
- Welcome newcomers and help them get started
- Focus on constructive criticism
- Respect differing viewpoints and experiences

## How to Contribute

### Reporting Bugs

Before submitting a bug report:
1. Check the [existing issues](https://github.com/yourusername/instagram-outreach/issues) to avoid duplicates
2. Ensure you're using the latest version
3. Collect relevant information (error messages, logs, environment details)

When reporting bugs, include:
- Clear description of the issue
- Steps to reproduce
- Expected vs actual behavior
- System information (OS, Python version, etc.)
- Relevant logs or error messages

### Suggesting Features

We appreciate feature suggestions! Please:
1. Check if the feature has already been suggested
2. Provide a clear use case
3. Explain why this feature would benefit users
4. Consider implementation complexity

### Pull Requests

#### Before You Start
1. Fork the repository
2. Create a new branch from `main`
3. Set up your development environment
4. Run existing tests to ensure everything works

#### Development Process
1. **Branch Naming**: Use descriptive names like `feature/add-retry-logic` or `fix/rate-limit-bug`
2. **Commits**: Write clear, concise commit messages
3. **Code Style**: Follow PEP 8 for Python code
4. **Documentation**: Update README and docstrings as needed
5. **Tests**: Add tests for new features when applicable

#### Submitting Your PR
1. Ensure your code passes all tests
2. Update documentation if needed
3. Write a clear PR description including:
   - What changes were made
   - Why they were made
   - Any breaking changes
   - Related issues

### Code Style Guidelines

#### Python
- Follow PEP 8 style guide
- Use meaningful variable and function names
- Add docstrings to functions and classes
- Keep functions focused and small
- Handle exceptions appropriately

Example:
```python
def send_message(username: str, message: str) -> bool:
    """
    Send a direct message to an Instagram user.

    Args:
        username: Instagram username without @ symbol
        message: Message content to send

    Returns:
        bool: True if message sent successfully, False otherwise

    Raises:
        RateLimitError: If rate limit is exceeded
    """
    # Implementation here
    pass
```

#### JavaScript/HTML
- Use consistent indentation (2 spaces)
- Follow modern ES6+ practices
- Keep HTML semantic and accessible
- Comment complex logic

### Testing

Before submitting:
1. Test basic functionality manually
2. Run any existing automated tests
3. Test edge cases and error conditions
4. Verify the UI works correctly
5. Check for security vulnerabilities

### Security

**IMPORTANT**: Never commit:
- API keys or credentials
- Personal information
- Session tokens
- Any sensitive data

If you accidentally commit sensitive data:
1. Remove it immediately
2. Force push to overwrite history
3. Notify maintainers
4. Rotate any exposed credentials

### Documentation

Good documentation is crucial. Please:
- Update README for new features
- Add inline comments for complex code
- Update API documentation
- Include examples where helpful

### Getting Help

If you need help:
1. Check existing documentation
2. Search closed issues
3. Ask in discussions
4. Open a new issue with your question

## Development Setup

### Prerequisites
- Python 3.7+
- pip package manager
- Virtual environment tool (venv or virtualenv)
- Git

### Local Development
```bash
# Clone your fork
git clone https://github.com/yourusername/instagram-outreach.git
cd instagram-outreach

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment variables
cp .env.example .env
# Edit .env with your test credentials

# Run the application
python app.py
```

### Testing Changes
1. Test with a test Instagram account
2. Use small datasets first
3. Monitor rate limits carefully
4. Check error handling

## Community

- Be welcoming to newcomers
- Help review pull requests
- Share your use cases and feedback
- Spread the word about the project

## Recognition

Contributors will be:
- Listed in the project README
- Credited in release notes
- Appreciated by the community!

## Questions?

Feel free to:
- Open an issue for questions
- Start a discussion
- Contact maintainers

Thank you for contributing to making Instagram outreach automation better for everyone!