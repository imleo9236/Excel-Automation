#!/usr/bin/env python3
"""반복적인 엑셀 작업을 자동화하는 간단한 CLI 도구."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


HEADER_FILL = PatternFill(fill_type="solid", start_color="1F4E78", end_color="1F4E78")
HEADER_FONT = Font(color="FFFFFF", bold=True)
HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center")


@dataclass
class ProcessConfig:
    input_path: Path
    output_path: Path
    sheet_name: Optional[str]
    sum_start_col: int
    sum_end_col: int


class ExcelAutomation:
    """엑셀 데이터 정리 + 합계 열 추가 + 자동 너비 조절."""

    @staticmethod
    def format_header(sheet) -> None:
        for cell in sheet[1]:
            if cell.value is None:
                continue
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = HEADER_ALIGNMENT

    @staticmethod
    def clean_whitespace(sheet) -> None:
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                if isinstance(cell.value, str):
                    cell.value = cell.value.strip()

    @staticmethod
    def add_total_column(sheet, start_col: int, end_col: int) -> None:
        total_col = sheet.max_column + 1
        total_col_letter = get_column_letter(total_col)
        start_col_letter = get_column_letter(start_col)
        end_col_letter = get_column_letter(end_col)

        sheet.cell(row=1, column=total_col, value="합계")

        for row_idx in range(2, sheet.max_row + 1):
            formula = f"=SUM({start_col_letter}{row_idx}:{end_col_letter}{row_idx})"
            sheet.cell(row=row_idx, column=total_col, value=formula)

        # 합계 열 숫자 포맷 지정
        for row_idx in range(2, sheet.max_row + 1):
            sheet[f"{total_col_letter}{row_idx}"].number_format = "#,##0"

    @staticmethod
    def auto_adjust_width(sheet) -> None:
        for col_cells in sheet.columns:
            max_len = 0
            for cell in col_cells:
                value = "" if cell.value is None else str(cell.value)
                max_len = max(max_len, len(value))

            adjusted_width = min(max_len + 2, 50)
            col_idx = col_cells[0].column
            col_letter = get_column_letter(col_idx)
            sheet.column_dimensions[col_letter].width = adjusted_width

    def process(self, config: ProcessConfig) -> Path:
        workbook = load_workbook(config.input_path)
        sheet = workbook[config.sheet_name] if config.sheet_name else workbook.active

        self.clean_whitespace(sheet)
        self.add_total_column(sheet, config.sum_start_col, config.sum_end_col)
        self.format_header(sheet)
        self.auto_adjust_width(sheet)
        sheet.freeze_panes = "A2"

        config.output_path.parent.mkdir(parents=True, exist_ok=True)
        workbook.save(config.output_path)
        return config.output_path


def parse_args() -> ProcessConfig:
    parser = argparse.ArgumentParser(description="엑셀 반복 작업 자동화 스크립트")
    parser.add_argument("--input", required=True, help="입력 엑셀 파일 경로 (.xlsx)")
    parser.add_argument("--output", required=True, help="출력 엑셀 파일 경로 (.xlsx)")
    parser.add_argument("--sheet", help="작업할 시트 이름 (기본값: 활성 시트)")
    parser.add_argument("--sum-start-col", type=int, default=2, help="합계 시작 열 번호 (기본값: 2=B)")
    parser.add_argument("--sum-end-col", type=int, default=4, help="합계 끝 열 번호 (기본값: 4=D)")

    args = parser.parse_args()

    if args.sum_start_col > args.sum_end_col:
        raise SystemExit("sum-start-col은 sum-end-col보다 작거나 같아야 합니다.")

    return ProcessConfig(
        input_path=Path(args.input),
        output_path=Path(args.output),
        sheet_name=args.sheet,
        sum_start_col=args.sum_start_col,
        sum_end_col=args.sum_end_col,
    )


def main() -> None:
    config = parse_args()
    output = ExcelAutomation().process(config)
    print(f"완료: {output}")


if __name__ == "__main__":
    main()
