from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, JSON, Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str | None] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(60), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="user")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_sign_in_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    totp_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    totp_reenrollment_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    totp_secret_encrypted: Mapped[str | None] = mapped_column(String(512))
    pending_totp_secret_encrypted: Mapped[str | None] = mapped_column(String(512))
    last_totp_step: Mapped[int | None] = mapped_column(Integer)
    failed_totp_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class PendingAuthChallenge(Base):
    __tablename__ = "pending_auth_challenges"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    return_to: Mapped[str] = mapped_column(String(2048), nullable=False, default="/")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    failed_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    csrf_token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    second_factor_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    last_activity_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class BackupCode(Base):
    __tablename__ = "backup_codes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class LoginAttempt(Base):
    __tablename__ = "login_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_key: Mapped[str] = mapped_column(String(64), nullable=False)
    is_second_factor: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    __table_args__ = (Index("ix_login_attempts_key_created", "account_key", "created_at"),)


class LoginThrottle(Base):
    __tablename__ = "login_throttles"

    account_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AuthRequestLimit(Base):
    __tablename__ = "auth_request_limits"

    peer_ip: Mapped[str] = mapped_column(String(45), primary_key=True)
    timestamps: Mapped[list[float]] = mapped_column(JSON, nullable=False)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)


class SecurityAuditLog(Base):
    __tablename__ = "security_audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    target_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    outcome: Mapped[str] = mapped_column(String(16), nullable=False, default="unknown", server_default="unknown")
    reason: Mapped[str | None] = mapped_column(String(64))
    ip_address: Mapped[str | None] = mapped_column(String(45))
    details: Mapped[dict[str, str | int | None] | None] = mapped_column(JSON)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    doc_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    uploaded_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    publisher: Mapped[str] = mapped_column(String(255), nullable=False)
    s3_object_key: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    sync_status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="WAITING", server_default="WAITING"
    )
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    provider_job_id: Mapped[str | None] = mapped_column(String(255))
    failure_detail: Mapped[str | None] = mapped_column(String(512))

    __table_args__ = (
        CheckConstraint(
            "file_size_bytes > 0 AND file_size_bytes <= 10000000",
            name="ck_knowledge_documents_file_size_bytes",
        ),
        CheckConstraint(
            "sync_status IN ('WAITING', 'PROCESSING', 'READY', 'FAILED')",
            name="ck_knowledge_documents_sync_status",
        ),
        Index("ix_knowledge_documents_sync_status", "sync_status"),
    )


class InitialAdministrator(Base):
    __tablename__ = "initial_administrator"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)


class EmailDetectionResult(Base):
    __tablename__ = "email_detection_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    input_type: Mapped[str] = mapped_column(String(20), nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(16), nullable=False)
    warning_signs: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    result_source: Mapped[str] = mapped_column(String(16), nullable=False)
    subject_preview: Mapped[str | None] = mapped_column(String(80), nullable=True)
    sender_preview: Mapped[str | None] = mapped_column(String(254), nullable=True)
    address_preview: Mapped[str | None] = mapped_column(String(200), nullable=True)
    findings: Mapped[list[dict[str, str]] | None] = mapped_column(JSON, nullable=True)
    advice: Mapped[str | None] = mapped_column(Text, nullable=True)
    sources: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    ai_completed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="0",
    )

    __table_args__ = (
        Index("ix_email_detection_results_user_created_at", "user_id", "created_at"),
        Index(
            "ix_email_detection_results_user_risk_created",
            "user_id",
            "risk_level",
            "created_at",
        ),
        Index(
            "ix_email_detection_results_user_type_created",
            "user_id",
            "input_type",
            "created_at",
        ),
    )


class DetectionFeedback(Base):
    __tablename__ = "detection_feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    result_id: Mapped[int] = mapped_column(
        ForeignKey("email_detection_results.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reason: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default="SUBMITTED",
        server_default="SUBMITTED",
        index=True,
    )
    outcome: Mapped[str | None] = mapped_column(String(32), nullable=True)
    admin_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "reason IN ('SHOULD_BE_HIGHER', 'SHOULD_BE_LOWER', 'EXPLANATION_WRONG', 'OTHER')",
            name="ck_detection_feedback_reason",
        ),
        CheckConstraint(
            "status IN ('SUBMITTED', 'IN_REVIEW', 'RESOLVED')",
            name="ck_detection_feedback_status",
        ),
        CheckConstraint(
            "outcome IS NULL OR outcome IN ('CORRECTED', 'NO_CHANGE')",
            name="ck_detection_feedback_outcome",
        ),
        Index("ix_detection_feedback_user_created", "user_id", "created_at"),
        Index("ix_detection_feedback_result_status", "result_id", "status"),
        Index(
            "uq_detection_feedback_one_open_per_result",
            "result_id",
            unique=True,
            postgresql_where=text("status IN ('SUBMITTED', 'IN_REVIEW')"),
            sqlite_where=text("status IN ('SUBMITTED', 'IN_REVIEW')"),
        ),
    )


class DetectionFeedbackComment(Base):
    __tablename__ = "detection_feedback_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    feedback_id: Mapped[int] = mapped_column(
        ForeignKey("detection_feedback.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    author_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    text: Mapped[str] = mapped_column(String(500), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    __table_args__ = (
        CheckConstraint("length(text) <= 500", name="ck_detection_feedback_comments_text_length"),
        Index("ix_detection_feedback_comments_feedback_created", "feedback_id", "created_at"),
    )


class LessonCategory(Base):
    __tablename__ = "lesson_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class Lesson(Base):
    __tablename__ = "lessons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("lesson_categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    summary: Mapped[str] = mapped_column(String(500), nullable=False)
    body_sanitised: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default="DRAFT",
        server_default="DRAFT",
        index=True,
    )
    author_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    tags: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    reading_time_mins: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    __table_args__ = (
        CheckConstraint(
            "status IN ('DRAFT', 'PUBLISHED')",
            name="ck_lessons_status",
        ),
        CheckConstraint(
            "reading_time_mins >= 1",
            name="ck_lessons_reading_time_mins",
        ),
        Index("ix_lessons_category_status", "category_id", "status"),
    )


class LessonRead(Base):
    __tablename__ = "lesson_reads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lessons.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    read_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    __table_args__ = (
        UniqueConstraint("user_id", "lesson_id", name="uq_lesson_reads_user_lesson"),
        Index("ix_lesson_reads_user_lesson", "user_id", "lesson_id"),
    )


class Quiz(Base):
    __tablename__ = "quizzes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("lesson_categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default="DRAFT",
        server_default="DRAFT",
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    __table_args__ = (
        CheckConstraint("status IN ('DRAFT', 'PUBLISHED')", name="ck_quizzes_status"),
        Index("ix_quizzes_category_status", "category_id", "status"),
    )


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    quiz_id: Mapped[int] = mapped_column(
        ForeignKey("quizzes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    display_order: Mapped[int] = mapped_column(Integer, nullable=False)
    question_type: Mapped[str] = mapped_column(String(20), nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    lesson_id: Mapped[int | None] = mapped_column(
        ForeignKey("lessons.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    __table_args__ = (
        UniqueConstraint("quiz_id", "display_order", name="uq_quiz_questions_quiz_order"),
        CheckConstraint(
            "question_type IN ('MULTIPLE_CHOICE', 'TRUE_FALSE')",
            name="ck_quiz_questions_question_type",
        ),
        CheckConstraint("display_order >= 1", name="ck_quiz_questions_display_order"),
    )


class QuizOption(Base):
    __tablename__ = "quiz_options"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    question_id: Mapped[int] = mapped_column(
        ForeignKey("quiz_questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    display_order: Mapped[int] = mapped_column(Integer, nullable=False)
    option_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    __table_args__ = (
        UniqueConstraint("question_id", "display_order", name="uq_quiz_options_question_order"),
        CheckConstraint("display_order >= 1", name="ck_quiz_options_display_order"),
    )


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    quiz_id: Mapped[int] = mapped_column(
        ForeignKey("quizzes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    total: Mapped[int] = mapped_column(Integer, nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    __table_args__ = (
        CheckConstraint("score >= 0", name="ck_quiz_attempts_score"),
        CheckConstraint("total >= 1", name="ck_quiz_attempts_total"),
        CheckConstraint("score <= total", name="ck_quiz_attempts_score_total"),
        Index("ix_quiz_attempts_user_quiz_submitted", "user_id", "quiz_id", "submitted_at"),
    )


class QuizAttemptAnswer(Base):
    __tablename__ = "quiz_attempt_answers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    attempt_id: Mapped[int] = mapped_column(
        ForeignKey("quiz_attempts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_id: Mapped[int | None] = mapped_column(
        ForeignKey("quiz_questions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    chosen_option_id: Mapped[int | None] = mapped_column(
        ForeignKey("quiz_options.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    was_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    question_text_snapshot: Mapped[str] = mapped_column(Text, nullable=False)
    options_snapshot: Mapped[list[dict[str, object]]] = mapped_column(JSON, nullable=False)
    chosen_option_text_snapshot: Mapped[str] = mapped_column(Text, nullable=False)
    correct_option_text_snapshot: Mapped[str] = mapped_column(Text, nullable=False)
    explanation_snapshot: Mapped[str] = mapped_column(Text, nullable=False)
    lesson_id_snapshot: Mapped[int | None] = mapped_column(Integer, nullable=True)
    lesson_slug_snapshot: Mapped[str | None] = mapped_column(String(100), nullable=True)

    __table_args__ = (
        UniqueConstraint("attempt_id", "question_id", name="uq_quiz_attempt_answers_attempt_question"),
    )