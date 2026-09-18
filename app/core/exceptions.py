class AppError(Exception):
    """Базовое исключение приложения."""
    status_code: int = 500
    detail: str = "Internal error"

    def __init__(self, detail: str | None = None):
        # Пустой detail игнорируем — используем дефолт класса.
        if detail:
            self.detail = detail
        super().__init__(self.detail)

"""==========Базовые ошибки=========="""
class UnauthorizedError(AppError):
    """Ошибка авторизации"""
    status_code = 401
    detail = "Unauthorized"


class ForbiddenError(AppError):
    """Не хватает прав"""
    status_code = 403
    detail = "Forbidden"


class NotFoundError(AppError):
    """Не найдено"""
    status_code = 404
    detail = "Not found"


class ConflictError(AppError):
    """Конфликт"""
    status_code = 409
    detail = "Conflict"


class ValidationError(AppError):
    """Ошибка валидации"""
    status_code = 422
    detail = "Validation error"


class RateLimitError(AppError):
    """Превышен лимит запросов"""
    status_code = 429
    detail = "Too many requests"


"""==========Доменные ошибки=========="""

# Auth
class InvalidCredentialsError(UnauthorizedError):
    """Неверный email или пароль"""
    detail = "Invalid credentials"

class EmailAlreadyRegisteredError(ConflictError):
    """Email занят"""
    detail = "Email already registered"

class InactiveUserError(ForbiddenError):
    """Пользователь заблокирован. На будущее"""
    detail = "Inactive user"


# Object not found
class StudentNotFoundError(NotFoundError):
    detail = "Student not found"

class GroupNotFoundError(NotFoundError):
    detail = "Group not found"

class LessonNotFoundError(NotFoundError):
    detail = "Lesson not found"

class ExamNotFoundError(NotFoundError):
    detail = "Exam not found"


# Conflicts
class GroupNameConflictError(ConflictError):
    """Группа с этим именем уже есть"""
    detail = "Group with this name already exists"

class LessonConflictError(ConflictError):
    """Занятие пересекается по времени с другим"""
    detail = "Lesson overlaps with existing one"

class InsufficientFundsError(ConflictError):
    """Ошибка отрицательного баланса"""
    detail = "Insufficient funds"

class StudentHasLessonsError(ConflictError):
    """Нельзя удалить ученика, если у него есть занятия"""
    detail = "Student has lessons"

class GroupHasLessonsError(ConflictError):
    """Нельзя удалить группу, если у нее есть занятия"""
    detail = "Group has lessons"


# Exam validation
class InvalidSubjectForExamError(ValidationError):
    detail = "Invalid subject for this exam type"

class InvalidScoreForExamError(ValidationError):
    detail = "Score cannot exceed max score"