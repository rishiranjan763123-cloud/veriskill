from enum import StrEnum


class ReportType(StrEnum):
    COHORT = "cohort"
    PLACEMENTS = "placements"
    MOCK = "mock"
    STUDENTS = "students"


class ReportFormat(StrEnum):
    XLSX = "xlsx"
    PDF = "pdf"
    HTML = "html"
