import tkinter as tk
from tkinter import filedialog, messagebox
import pandas as pd
import os
import numpy as np

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from tkinter import ttk
import serial

try:
    from serial.tools import list_ports
except Exception:
    list_ports = None

from pymodbus.client import ModbusSerialClient

from pymodbus.pdu import ModbusPDU


FC_WRITE_MULTIPLE_RATIO_LMT = 0x41
MAX_WRITE_REG = 80

# =========================================================
# HW Up/ Lo LIMITS
# ---------------------------------------------------------
# - odd IR Size: 1,3,5,...,999
#   (쉼표/공백/탭/줄바꿈 아무거나 섞여도 OK)
# =========================================================
HW_ODD_IR = np.arange(1, 1000, 2, dtype=float)  # 1..999 odd (500개)


HW_UP395_ODD_STR = """
99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	96.9	94	91.1	88.2	85.3	82.4	79.5	76.6	73.7	71	70.1	69.2	68.3	67.6	66.8	66.1	65.4	64.8	64.1	63.5	62.9	62.3	61.7	61.2	60.7	60.2	59.7	59.3	58.8	58.4	58	57.6	57.2	56.9	56.5	56.2	55.9	55.6	55.3	55.1	54.8	54.6	54.3	54.1	53.9	53.7	53.5	53.4	53.2	53.1	52.9	52.8	52.7	52.6	52.5	52.4	52.3	52.2	52.2	52.1	52	52	52	51.9	51.9	51.9	51.9	51.9	51.9	51.9	51.9	51.9	51.9	51.9	51.9	52	52	52	52.1	52.1	52.2	52.2	52.3	52.3	52.4	52.5	52.5	52.6	52.6	52.7	52.8	52.9	52.9	53	53.1	53.2	53.2	53.3	53.4	53.5	53.6	53.6	53.7	53.8	53.9	54	54	54.1	54.2	54.3	54.4	54.5	54.5	54.6	54.7	54.8	54.9	54.9	55	55.1	55.2	55.3	55.3	55.4	55.5	55.6	55.6	55.7	55.8	55.8	55.9	56	56	56.1	56.2	56.2	56.3	56.4	56.4	56.5	56.5	56.6	56.6	56.7	56.8	56.8	56.9	56.9	57	57	57.1	57.1	57.1	57.2	57.2	57.3	57.3	57.3	57.4	57.4	57.5	57.5	57.5	57.6	57.6	57.6	57.7	57.7	57.7	57.7	57.8	57.8	57.8	57.9	57.9	57.9	57.9	58	58	58	58	58	58.1	58.1	58.1	58.1	58.2	58.2	58.2	58.2	58.2	58.3	58.3	58.3	58.3	58.3	58.4	58.4	58.4	58.4	58.4	58.5	58.5	58.5	58.5	58.6	58.6	58.6	58.6	58.7	58.7	58.7	58.8	58.8	58.8	58.8	58.9	58.9	58.9	59	59	59	59.1	59.1	59.2	59.2	59.2	59.3	59.3	59.4	59.4	59.5	59.5	59.6	59.6	59.7	59.7	59.8	59.9	59.9	60	60	60.1	60.2	60.2	60.3	60.4	60.5	60.5	60.6	60.7	60.8	60.8	60.9	61	61.1	61.2	61.3	61.4	61.5	61.6	61.7	61.8	61.9	62	62.1	62.2	62.3	62.4	62.5	62.6	62.7	62.9	63	63.1	63.2	63.4	63.5	63.6	63.8	63.9	64	64.2	64.3	64.4	64.6	64.7	64.9	65	65.2	65.3	65.5	65.6	65.8	66	66.1	66.3	66.5	66.6	66.8	67	67.1	67.3	67.5	67.7	67.8	68	68.2	68.4	68.6	68.8	68.9	69.1	69.3	69.5	69.7	69.9	70.1	70.3	70.5	70.7	70.9	71.1	71.3	71.5	71.7	71.9	72.1	72.3	72.6	72.8	73	73.2	73.4	73.6	73.8	74.1	74.3	74.5	74.7	74.9	75.2	75.4	75.6	75.8	76	76.3	76.5	76.7	76.9	77.2	77.4	77.6	77.8	78.1	78.3	78.5	78.7	79	79.2	79.4	79.6	79.9	80.1	80.3	80.6	80.8	81	81.2	81.5	81.7	81.9	82.1	82.4	82.6	82.8	83	83.3	83.5	83.7	83.9	84.2	84.4	84.6	84.8	85	85.3	85.5	85.7	85.9	86.1	86.4	86.6	86.8	87	87.2	87.4	87.6	87.9	88.1	88.3	88.5	88.7	88.9	89.1	89.3	89.6	89.8	90	90.2	90.4	90.6	90.8	91	91.2	91.4	91.6	91.9	92.1	92.3	92.5	92.7	92.9	93.1	93.3	93.5	93.7	93.9	94.1	94.3	94.6	94.8	95	95.2	95.4	95.6	95.8	96	96.3	96.5	96.7	96.9	97.1	97.4	97.6	97.8	98.1	98.3	98.5	98.8	99	99.2	99.5	99.7	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8
"""

HW_LO395_ODD_STR = """
25.4	25.2	24.9	24.7	24.5	24.3	24	23.8	23.6	23.5	23.3	23.1	23	22.8	22.7	22.5	22.4	22.3	22.1	22	21.9	21.8	21.7	21.6	21.5	21.5	21.4	21.3	21.3	21.2	21.1	21.1	21	21	21	20.9	20.9	20.9	20.8	20.8	20.8	20.8	20.8	20.8	20.7	20.7	20.7	20.7	20.7	20.7	20.7	20.7	20.8	20.8	20.8	20.8	20.8	20.8	20.8	20.8	20.9	20.9	20.9	20.8	20.7	20.6	20.5	20.4	20.4	20.3	20.2	20.2	20.1	20.1	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20.1	20.1	20.1	20.2	20.2	20.3	20.3	20.3	20.4	20.4	20.5	20.5	20.6	20.6	20.7	20.7	20.8	20.8	20.9	20.9	21	21.1	21.1	21.2	21.2	21.3	21.3	21.4	21.5	21.5	21.6	21.6	21.7	21.7	21.7	21.7	21.7	21.7	21.6	21.6	21.6	21.6	21.6	21.5	21.5	21.5	21.5	21.4	21.4	21.4	21.4	21.3	21.3	21.3	21.3	21.2	21.2	21.2	21.1	21.1	21.1	21.1	21	21	21	20.9	20.9	20.9	20.8	20.8	20.8	20.7	20.7	20.7	20.6	20.6	20.6	20.5	20.5	20.5	20.4	20.4	20.4	20.3	20.3	20.3	20.2	20.2	20.2	20.2	20.1	20.1	20.1	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20	20.1	20.1	20.2	20.2	20.3	20.3	20.4	20.4	20.5	20.5	20.6	20.6	20.7	20.8	20.8	20.9	20.9	21	21.1	21.1	21.2	21.3	21.4	21.4	21.5	21.6	21.7	21.8	21.8	21.9	22	22.1	22.2	22.3	22.4	22.5	22.5	22.6	22.7	22.8	22.9	23	23.1	23.2	23.3	23.5	23.6	23.7	23.8	23.9	24	24.1	24.2	24.4	24.5	24.6	24.7	24.8	25	25.1	25.2	25.4	25.5	25.6	25.7	25.9	26	26.2	26.3	26.4	26.6	26.7	26.9	27	27.2	27.3	27.5	27.6	27.8	27.9	28.1	28.2	28.4	28.5	28.7	28.9	29	29.2	29.4	29.5	29.7	29.9	30.1	30.2	30.4	30.6	30.8	31	31.1	31.3	31.5	31.7	31.9	32.1	32.3	32.5	32.7	32.9	33.1	33.3	33.5	33.7	33.9	34.1	34.3	34.5	34.7	35	35.2	35.4	35.6	35.8	36.1	36.3	36.5	36.8	37	37.3	37.5	37.7	38	38.2	38.5	38.7	39	39.3	39.5	39.8	40.1	40.3	40.6	40.9	41.2	41.5	41.7	42	42.3	42.6	42.9	43.2	43.6	43.9	44.2	44.5	44.8	45.2	45.5	45.8	46.2	46.5	46.9	47.2	47.6	48	48.3	48.7	49.1	49.5	49.9	50.3	50.7	51.1	51.5	51.9	52.3	52.8	53.2	53.6	54.1	54.6	55	55.5	56	56.5	57	57.5	58	58.5	59	59.5	60.1	60.6	61.2	61.8	62.3	62.9	63.5	64.1	64.7	65.4	66	66.6	67.3	68	68.6	69.3	70	70.7	71.5	72.2	73	73.7	74.5	75.3	76.1	76.9	77.7	78.5	79.4	80.3	81.2	82.1	83	83.9	84.8	85.8	86.8	87.7	88.6	89.5	90.4	91.3	92.2	93.1	94	94.9
"""

HW_UP530_ODD_STR = """
99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	96.1	92.4	88.7	85	81.3	77.6	73.9	70.2	66.5	62.3	60.8	59.3	57.8	56.4	55	53.7	52.4	51.1	49.9	48.7	47.5	46.4	45.4	44.5	43.5	42.6	41.8	40.9	40.1	39.3	38.6	37.8	37.1	36.4	35.7	35.1	34.5	33.9	33.3	32.7	32.2	31.7	31.2	30.7	30.2	29.8	29.4	29	28.6	28.2	27.8	27.5	27.2	26.8	26.5	26.3	26	25.7	25.5	25.3	25	24.8	24.6	24.4	24.3	24.1	23.9	23.8	23.7	23.5	23.4	23.3	23.2	23.1	23	23	22.9	22.8	22.8	22.7	22.7	22.7	22.6	22.6	22.6	22.6	22.6	22.6	22.6	22.6	22.6	22.6	22.7	22.7	22.7	22.7	22.8	22.8	22.9	22.9	22.9	23	23	23.1	23.2	23.2	23.3	23.3	23.4	23.5	23.5	23.6	23.7	23.7	23.8	23.9	23.9	24	24.1	24.2	24.2	24.3	24.4	24.4	24.5	24.6	24.7	24.7	24.8	24.9	25	25	25.1	25.2	25.2	25.3	25.4	25.4	25.5	25.6	25.6	25.7	25.8	25.8	25.9	25.9	26	26	26.1	26.2	26.2	26.3	26.3	26.4	26.4	26.5	26.5	26.6	26.6	26.6	26.7	26.7	26.8	26.8	26.8	26.9	26.9	26.9	27	27	27	27	27.1	27.1	27.1	27.1	27.2	27.2	27.2	27.2	27.2	27.3	27.3	27.3	27.3	27.3	27.3	27.3	27.3	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.3	27.3	27.3	27.3	27.3	27.3	27.3	27.3	27.3	27.3	27.3	27.3	27.3	27.3	27.3	27.3	27.3	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.4	27.5	27.5	27.5	27.5	27.5	27.5	27.6	27.6	27.6	27.6	27.7	27.7	27.7	27.8	27.8	27.8	27.9	27.9	27.9	28	28	28	28.1	28.1	28.2	28.2	28.3	28.3	28.4	28.4	28.5	28.6	28.6	28.7	28.8	28.8	28.9	29	29	29.1	29.2	29.3	29.3	29.4	29.5	29.6	29.7	29.8	29.9	30	30	30.1	30.2	30.3	30.5	30.6	30.7	30.8	30.9	31	31.1	31.2	31.4	31.5	31.6	31.7	31.9	32	32.1	32.3	32.4	32.5	32.7	32.8	33	33.1	33.3	33.4	33.6	33.7	33.9	34.1	34.2	34.4	34.6	34.7	34.9	35.1	35.3	35.4	35.6	35.8	36	36.2	36.4	36.6	36.8	37.1	37.3	37.5	37.7	38	38.2	38.4	38.7	38.9	39.1	39.4	39.6	39.9	40.1	40.4	40.7	40.9	41.2	41.4	41.7	42	42.3	42.5	42.8	43.1	43.4	43.7	44	44.3	44.6	44.9	45.2	45.5	45.8	46.1	46.4	46.8	47.1	47.4	47.7	48.1	48.4	48.8	49.1	49.4	49.8	50.2	50.5	50.9	51.3	51.6	52	52.4	52.8	53.2	53.5	53.9	54.3	54.8	55.2	55.6	56	56.4	56.9	57.3	57.7	58.2	58.6	59.1	59.6	60	60.5	61	61.5	61.9	62.4	62.9	63.5	64	64.5	65	65.6	66.1	66.7	67.2	67.8	68.4	68.9	69.5	70.1	70.7	71.4	72	72.6	73.2	73.9	74.6	75.2	75.9	76.6	77.3	78	78.7	79.5	80.2	80.9	81.7	82.5	83.3	84.1	84.9	85.7	86.6	87.4	88.3	89.1	90	90.9	91.9	92.8	93.8	94.7	95.7	96.7	97.7	98.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8	99.8
"""

HW_LO530_ODD_STR = """
29.2	28.3	27.4	26.5	25.6	24.8	24	23.3	22.5	21.8	21.1	20.5	19.8	19.2	18.6	18	17.5	17	16.4	15.9	15.5	15	14.6	14.1	13.7	13.4	13	12.6	12.3	12	11.6	11.3	11.1	10.8	10.5	10.3	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10	10.1	10.1	10.1	10.2	10.2	10.2	10.3	10.3	10.3	10.3	10.4	10.4	10.4	10.4	10.5	10.5	10.5	10.5	10.6	10.6	10.6	10.6	10.7	10.7	10.7	10.7	10.8	10.8	10.8	10.8	10.9	10.9	10.9	11	11	11	11	11.1	11.1	11.1	11.2	11.2	11.3	11.3	11.3	11.4	11.4	11.5	11.5	11.6	11.6	11.7	11.8	11.8	11.9	12	12	12.1	12.2	12.3	12.3	12.4	12.5	12.6	12.7	12.8	13	13.1	13.2	13.3	13.5	13.6	13.7	13.9	14.1	14.2	14.4	14.6	14.8	15	15.2	15.4	15.6	15.8	16.1	16.3	16.6	16.8	17.1	17.4	17.7	18	18.3	18.7	19	19.4	19.7	20.1	20.5	20.9	21.4	21.8	22.3	22.7	23.2	23.7	24.3	24.8	25.4	25.9	26.5	27.2	27.8	28.4	29.1	29.8	30.5	31.3	32	32.8	33.6	34.5	35.3	36.2	37.1	38.1	39	40	41	42.1	43.2	44.3	45.4	46.6	47.8	49	50.3	51.6	53	54.3	55.7	57.2	58.7	60.2	61.8	63.4	65	66.7	68.4	70.2	72.2	74.3	76.5	78.8	81.1	83.4	85.8	88.3	90.9	93.4
"""


def _parse_hw_odd_list(s: str, name: str) -> np.ndarray:
    """
    문자열에서 숫자만 파싱해서 float 배열로 변환.
    """
    s = s.replace(",", " ")
    tokens = []
    for t in s.split():
        tt = t.strip()
        if not tt:
            continue
        if tt.startswith("#"):
            continue
        tokens.append(tt)

    if not tokens:
        return np.array([], dtype=float)

    try:
        arr = np.array([float(x) for x in tokens], dtype=float)
    except Exception as e:
        raise ValueError(f"[{name}] 숫자 파싱 실패: {e}")

    if arr.size != 500:
        raise ValueError(f"[{name}] 값 개수 오류: {arr.size}개 (정상: 500개). "
                         f"odd IR Size 1..999에 대응하는 500개 숫자를 넣어야 합니다.")
    return arr


def build_hw_curves_or_none():
    """
    HW odd(1..999) up/lo 값
    IR Size = 1,3,5,...,999 만 반환.
    값이 비어있으면 None 반환.
    """
    up395_odd = _parse_hw_odd_list(HW_UP395_ODD_STR, "HW_UP395_ODD")
    lo395_odd = _parse_hw_odd_list(HW_LO395_ODD_STR, "HW_LO395_ODD")
    up530_odd = _parse_hw_odd_list(HW_UP530_ODD_STR, "HW_UP530_ODD")
    lo530_odd = _parse_hw_odd_list(HW_LO530_ODD_STR, "HW_LO530_ODD")

    if any(x.size == 0 for x in [up395_odd, lo395_odd, up530_odd, lo530_odd]):
        return None

    x_odd = np.arange(1, 1000, 2, dtype=float)  # 1,3,5,...,999

    expected = len(x_odd)
    for name, arr in {
        "up395": up395_odd,
        "lo395": lo395_odd,
        "up530": up530_odd,
        "lo530": lo530_odd
    }.items():
        if len(arr) != expected:
            raise ValueError(f"{name} 값 개수 오류: {len(arr)} (정상: {expected})")

    return {
        "x": x_odd,
        "up395": up395_odd,
        "lo395": lo395_odd,
        "up530": up530_odd,
        "lo530": lo530_odd
    }


class WriteMultipleRatioLmtResponse(ModbusPDU):
    function_code = FC_WRITE_MULTIPLE_RATIO_LMT
    rtu_frame_size = 8  # 1(unit)+1(fc)+2+2+2(CRC)

    def __init__(self, address=0, count=0, device_id=1, transaction=0, **kwargs):
        super().__init__(dev_id=device_id, transaction_id=transaction, **kwargs)
        self.address = int(address)
        self.count = int(count)

    def encode(self):
        return self.address.to_bytes(2, "big") + self.count.to_bytes(2, "big")

    def decode(self, data):
        self.address = int.from_bytes(data[0:2], "big")
        self.count   = int.from_bytes(data[2:4], "big")

    def get_response_pdu_size(self):
        return 5  # FC(1)+addr(2)+qty(2)


class WriteMultipleRatioLmtRequest(ModbusPDU):
    function_code = FC_WRITE_MULTIPLE_RATIO_LMT
    response = WriteMultipleRatioLmtResponse

    def __init__(self, address=0, values=None, device_id=1, transaction=0, **kwargs):
        super().__init__(dev_id=device_id, transaction_id=transaction, **kwargs)
        self.address = int(address)
        self.values = list(values or [])

    def encode(self):
        qty = len(self.values)
        payload = bytearray()
        payload += self.address.to_bytes(2, "big")
        payload += qty.to_bytes(2, "big")
        payload += (qty * 2).to_bytes(1, "big")
        for v in self.values:
            payload += int(v & 0xFFFF).to_bytes(2, "big")
        return bytes(payload)

    def decode(self, data):
        self.address = int.from_bytes(data[0:2], "big")
        self.count   = int.from_bytes(data[2:4], "big")

    def get_response_pdu_size(self):
        return 5


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Ratio Limit Calculator & Writer")
        self.root.geometry("1200x700")
        self.root.minsize(1000, 600)

        # 메뉴: 통신설정
        self.menubar = tk.Menu(self.root)
        self.root.config(menu=self.menubar)
        self.menubar.add_command(label="통신설정", command=self.open_comm_settings)

        self.slave_id = 1
        self.client = None

        # Modbus RTU 기본값 설정
        self.mb_com = tk.StringVar(value="")
        self.mb_baud = tk.IntVar(value=9600)          # 기본 9600
        self.mb_parity = tk.StringVar(value="None")   # None / Even / Odd
        self.mb_bytesize = tk.IntVar(value=8)         # 8
        self.mb_stopbits = tk.IntVar(value=1)         # 1
        self.mb_timeout = tk.DoubleVar(value=0.3)     # 0.3s

        self.df_raw = None
        self.df_step1 = None
        self.df_step2 = None
        self.df_step3 = None
        self.df_step4 = None
        self.df_step5 = None
        self.df_step6 = None
        self.df_step7 = None
        self.df_step8 = None

        # STEP8 base(오프셋 적용 전)
        self.df_step8_base = None

        self.file_path = ""

        # STEP1 limit
        self.r395_min, self.r395_max = 20, 99.8
        self.r530_min, self.r530_max = 10, 99.8

        # STEP8 최종 limit clip 범위(Offset 적용 후)
        self.limit395_min, self.limit395_max = 20.0, 99.8
        self.limit530_min, self.limit530_max = 10.0, 99.8

        # STEP6 k 값
        self.k = 1.0

        # Offset 기본값
        self.offset395 = tk.DoubleVar(value=2.0)
        self.offset530 = tk.DoubleVar(value=2.0)

        # STEP2 bin edges [lo, hi) 구간
        self.bin_edges = [1, 31, 81, 161, 301, 501, 651, 721, 781, 841, 901, 941, 971, 1001]

        # Bin mid 값 (Bin 1~13)
        self.bin_mid = [15, 55, 120, 230, 400, 575, 685, 750, 810, 870, 920, 955, 985]

        # Scatter/Line style
        self.pt_raw_size = 12
        self.pt_raw_alpha = 0.75
        self.pt_raw_edge = 0.0

        self.pt_s6_size = 14
        self.pt_s6_alpha = 0.90
        self.pt_s6_edge = 0.0

        self.limit_linewidth = 2.8
        self.limit_alpha = 0.95

        # HW limit line style
        self.hw_linewidth = 1.8
        self.hw_alpha = 0.85

        # Grid
        self.major_grid_alpha = 0.40
        self.minor_grid_alpha = 0.18
        self.minor_grid_on = True

        self.x_major_step = 100
        self.x_minor_step = 50
        self.y_major_step = 10
        self.y_minor_step = 5

        # -------------------------------------------------
        # HW curves 준비
        # -------------------------------------------------
        self.hw = None
        try:
            self.hw = build_hw_curves_or_none()
        except Exception as e:
            self.hw = None
            print("HW limit parse error:", e)

        # PanedWindow
        self.pw = tk.PanedWindow(self.root, orient="horizontal", sashrelief="raised")
        self.pw.pack(fill="both", expand=True)

        self.plot_frame = tk.Frame(self.pw, bd=1, relief="solid")
        self.pw.add(self.plot_frame, minsize=850)

        self.ctrl = tk.Frame(self.pw, bd=1, relief="solid", width=300)
        self.pw.add(self.ctrl, minsize=280)
        self.ctrl.pack_propagate(False)

        # Matplotlib canvas
        self.fig = Figure(figsize=(8, 5), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.fig.tight_layout()

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.plot_frame)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill="both", expand=True)

        self._init_axes()
        self.ax.text(0.5, 0.5, "Load CSV to draw scatter", ha="center", va="center",
                     transform=self.ax.transAxes)
        self.canvas.draw()

        # Buttons
        top_btn = tk.Frame(self.ctrl)
        top_btn.pack(fill="x", padx=12, pady=(18, 10))

        left_btn = tk.Frame(top_btn)
        left_btn.pack(side="left", fill="x", expand=True)

        tk.Button(left_btn, text="CSV Load", command=self.load_csv, width=18).pack(pady=(0, 8))

        self.file_label = tk.Label(left_btn, text="No file loaded", fg="blue",
                                   wraplength=200, justify="center")
        self.file_label.pack(pady=(0, 8))

        tk.Button(left_btn, text="Calculate", command=self.run_step8_all, width=18).pack(pady=8)
        tk.Button(left_btn, text="Save", command=self.save_all, width=18).pack(pady=8)
        tk.Button(left_btn, text="Write", command=lambda: self.write_ratio_limits_fc41(start_addr=254), width=18).pack(pady=8)

        right_box = tk.Frame(top_btn)
        right_box.pack(side="right", padx=(10, 0))

        # FW Version
        self.fw_version_var = tk.StringVar(value="FW Ver: ___")

        self.lbl_fw = tk.Label(
            right_box,
            textvariable=self.fw_version_var,
            fg="black",
            font=("Arial", 10, "bold")
        )
        self.lbl_fw.pack(pady=(0, 4))

        # 토글 상태 변수
        self.conn_state = False

        # Connect 버튼
        self.btn_toggle = ttk.Button(
            right_box,
            text="Connect",
            command=self.toggle_connection,
            width=14
        )
        self.btn_toggle.pack()

        # Offset controls
        off_box = tk.LabelFrame(self.ctrl, text="Limit Curve Offset", padx=8, pady=8)
        off_box.pack(fill="x", padx=12, pady=(0, 12))

        tk.Label(off_box, text="Limit_395 Offset").grid(row=0, column=0, sticky="w")
        tk.Entry(off_box, textvariable=self.offset395, width=10).grid(row=0, column=1, sticky="w", padx=(8, 0))

        tk.Label(off_box, text="Limit_530 Offset").grid(row=1, column=0, sticky="w", pady=(6, 0))
        tk.Entry(off_box, textvariable=self.offset530, width=10).grid(row=1, column=1, sticky="w",
                                                                       padx=(8, 0), pady=(6, 0))

        self.offset395.trace_add("write", lambda *args: self.apply_step8_offset_and_redraw())
        self.offset530.trace_add("write", lambda *args: self.apply_step8_offset_and_redraw())

        # Show/Hide
        box = tk.LabelFrame(self.ctrl, text="Show / Hide", padx=8, pady=8)
        box.pack(fill="x", padx=12, pady=(0, 12))

        self.v_raw395 = tk.BooleanVar(value=True)
        self.v_raw530 = tk.BooleanVar(value=True)
        self.v_s6_395 = tk.BooleanVar(value=False)
        self.v_s6_530 = tk.BooleanVar(value=False)
        self.v_lim395 = tk.BooleanVar(value=False)
        self.v_lim530 = tk.BooleanVar(value=False)

        # HW show/hide (default OFF)
        self.v_hw_up395 = tk.BooleanVar(value=False)
        self.v_hw_lo395 = tk.BooleanVar(value=False)
        self.v_hw_up530 = tk.BooleanVar(value=False)
        self.v_hw_lo530 = tk.BooleanVar(value=False)

        def cb(text, var):
            return tk.Checkbutton(box, text=text, variable=var, command=self.redraw_plot)

        cb("Raw R395", self.v_raw395).pack(anchor="w")
        cb("Raw R530", self.v_raw530).pack(anchor="w")
        cb("Filter R395", self.v_s6_395).pack(anchor="w")
        cb("Filter R530", self.v_s6_530).pack(anchor="w")
        cb("Limit_395", self.v_lim395).pack(anchor="w")
        cb("Limit_530", self.v_lim530).pack(anchor="w")

        cb("HW Up_395", self.v_hw_up395).pack(anchor="w")
        cb("HW Lo_395", self.v_hw_lo395).pack(anchor="w")
        cb("HW Up_530", self.v_hw_up530).pack(anchor="w")
        cb("HW Lo_530", self.v_hw_lo530).pack(anchor="w")

    def log_msg(self, msg: str):
        print(msg, flush=True)

    def _scan_com_ports(self):
        if list_ports is None:
            return []
        ports = []
        for p in list_ports.comports():
            ports.append(p.device)
        return ports

    def open_comm_settings(self):
        win = tk.Toplevel(self.root)
        win.title("통신설정")
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()

        frm = tk.Frame(win, padx=12, pady=12)
        frm.pack(fill="both", expand=True)

        def row(label, widget, r):
            tk.Label(frm, text=label, width=10, anchor="w").grid(row=r, column=0, sticky="w", pady=4)
            widget.grid(row=r, column=1, sticky="we", pady=4)

        ports = self._scan_com_ports()
        com_cb = ttk.Combobox(frm, values=ports, textvariable=self.mb_com, width=12, state="readonly")
        if not self.mb_com.get():
            if ports:
                self.mb_com.set(ports[0])

        row("COM Port", com_cb, 0)

        def do_refresh():
            new_ports = self._scan_com_ports()
            com_cb["values"] = new_ports
            if new_ports and (self.mb_com.get() not in new_ports):
                self.mb_com.set(new_ports[0])

        ttk.Button(frm, text="Refresh", command=do_refresh, width=10).grid(row=0, column=2, padx=(10, 0))

        baud_cb = ttk.Combobox(frm, values=[9600, 19200, 38400, 57600, 115200],
                               textvariable=self.mb_baud, width=12, state="readonly")
        row("Baudrate", baud_cb, 1)

        parity_cb = ttk.Combobox(frm, values=["None", "Even", "Odd"],
                                 textvariable=self.mb_parity, width=12, state="readonly")
        row("Parity", parity_cb, 2)

        bytesize_cb = ttk.Combobox(frm, values=[7, 8],
                                   textvariable=self.mb_bytesize, width=12, state="readonly")
        row("ByteSize", bytesize_cb, 3)

        stopbits_cb = ttk.Combobox(frm, values=[1, 2],
                                   textvariable=self.mb_stopbits, width=12, state="readonly")
        row("StopBits", stopbits_cb, 4)

        timeout_ent = tk.Entry(frm, textvariable=self.mb_timeout, width=14)
        row("TimeOut (s)", timeout_ent, 5)

        frm.grid_columnconfigure(1, weight=1)

        btns = tk.Frame(win, padx=12, pady=10)
        btns.pack(fill="x")

        def on_ok():
            if not self.mb_com.get().strip():
                messagebox.showwarning("Warning", "COM Port를 선택하세요.")
                return

            try:
                float(self.mb_timeout.get())
            except Exception:
                messagebox.showwarning("Warning", "Timeout은 숫자여야 합니다. 예) 0.3")
                return

            win.destroy()

        def on_cancel():
            win.destroy()

        ttk.Button(btns, text="OK", command=on_ok, width=12).pack(side="left")
        ttk.Button(btns, text="Cancel", command=on_cancel, width=12).pack(side="right")

    # -------------------------
    # Plot helpers
    # -------------------------
    def _init_axes(self):
        from matplotlib.ticker import MultipleLocator

        self.ax.clear()
        self.ax.set_title("Ratio Limit")
        self.ax.set_xlabel("IR Size")
        self.ax.set_ylabel("Ratio")
        self.ax.set_ylim(0, 100)

        self.ax.xaxis.set_major_locator(MultipleLocator(self.x_major_step))
        self.ax.xaxis.set_minor_locator(MultipleLocator(self.x_minor_step))
        self.ax.yaxis.set_major_locator(MultipleLocator(self.y_major_step))
        self.ax.yaxis.set_minor_locator(MultipleLocator(self.y_minor_step))

        self.ax.grid(True, which="major", alpha=self.major_grid_alpha)
        if self.minor_grid_on:
            self.ax.grid(True, which="minor", alpha=self.minor_grid_alpha)

        self.canvas.draw()

    def _normalize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        cols = set(df.columns)
        if {"IR Size", "R395", "R530"}.issubset(cols):
            return df
        if {"X", "Y1", "Y2"}.issubset(cols):
            return df.rename(columns={"X": "IR Size", "Y1": "R395", "Y2": "R530"})
        raise ValueError("필요 컬럼: IR Size, R395, R530 (또는 X, Y1, Y2)")

    def get_step8_odd_only(self) -> pd.DataFrame:
        if self.df_step8 is None or self.df_step8.empty:
            return pd.DataFrame(columns=["IR Size", "Limit_395", "Limit_530"])

        s8 = self.df_step8.copy()
        s8["IR Size"] = pd.to_numeric(s8["IR Size"], errors="coerce")
        s8 = s8.dropna(subset=["IR Size"]).copy()
        s8 = s8[s8["IR Size"].astype(int) % 2 == 1].copy()
        s8 = s8.sort_values("IR Size").reset_index(drop=True)
        return s8[["IR Size", "Limit_395", "Limit_530"]]

    def report_up_lo_criteria_violation_ir_sizes(self):
        if self.df_step8 is None or self.df_step8.empty:
            return
        if self.hw is None:
            return

        s8_odd = self.get_step8_odd_only().copy()
        if s8_odd.empty:
            return

        hw_df = pd.DataFrame({
            "IR Size": self.hw["x"],
            "HW_Up_395": self.hw["up395"],
            "HW_Lo_395": self.hw["lo395"],
            "HW_Up_530": self.hw["up530"],
            "HW_Lo_530": self.hw["lo530"],
        })

        m = s8_odd.merge(hw_df, on="IR Size", how="inner")

        for c in ["Limit_395", "Limit_530", "HW_Up_395", "HW_Lo_395", "HW_Up_530", "HW_Lo_530"]:
            m[c] = pd.to_numeric(m[c], errors="coerce")

        m = m.dropna(subset=["Limit_395", "Limit_530", "HW_Up_395", "HW_Lo_395", "HW_Up_530", "HW_Lo_530"]).copy()
        if m.empty:
            return

        v_395_up = m.loc[m["Limit_395"] > m["HW_Up_395"], "IR Size"].astype(int).tolist()
        v_395_lo = m.loc[m["Limit_395"] < m["HW_Lo_395"], "IR Size"].astype(int).tolist()
        v_530_up = m.loc[m["Limit_530"] > m["HW_Up_530"], "IR Size"].astype(int).tolist()
        v_530_lo = m.loc[m["Limit_530"] < m["HW_Lo_530"], "IR Size"].astype(int).tolist()

        total = len(v_395_up) + len(v_395_lo) + len(v_530_up) + len(v_530_lo)
        if total == 0:
            messagebox.showinfo("Up / Lo limit Check", "OK : 산출한 395/ 530 limit 이 기준 Up/Lo limit 범위 안에 있습니다.")
            return

        def fmt_list(lst, max_show=30):
            if not lst:
                return "없음"
            if len(lst) <= max_show:
                return ", ".join(map(str, lst))
            head = ", ".join(map(str, lst[:max_show]))
            return f"{head}, ... (+{len(lst)-max_show}개)"

        msg = (
            "[Up/Lo Limit Out-of-Range IR Size]\n\n"
            f"395 > HW Up  : {len(v_395_up)}개\n  {fmt_list(v_395_up)}\n\n"
            f"395 < HW Lo  : {len(v_395_lo)}개\n  {fmt_list(v_395_lo)}\n\n"
            f"530 > HW Up  : {len(v_530_up)}개\n  {fmt_list(v_530_up)}\n\n"
            f"530 < HW Lo  : {len(v_530_lo)}개\n  {fmt_list(v_530_lo)}\n"
        )
        messagebox.showwarning("Up / Lo limit Check (Violation)", msg)

    def apply_step8_offset_and_redraw(self):
        if self.df_step8_base is None or self.df_step8_base.empty:
            return

        try:
            off395 = float(self.offset395.get())
            off530 = float(self.offset530.get())
        except Exception:
            return

        s8 = self.df_step8_base.copy()
        if "IR Size" not in s8.columns:
            return

        s8["Limit_395"] = pd.to_numeric(s8["Limit_395"], errors="coerce") + off395
        s8["Limit_530"] = pd.to_numeric(s8["Limit_530"], errors="coerce") + off530

        s8["Limit_395"] = pd.to_numeric(s8["Limit_395"], errors="coerce").clip(self.limit395_min, self.limit395_max)
        s8["Limit_530"] = pd.to_numeric(s8["Limit_530"], errors="coerce").clip(self.limit530_min, self.limit530_max)

        self.df_step8 = s8
        self.redraw_plot()

    def redraw_plot(self):
        self._init_axes()
        any_drawn = False

        if self.df_raw is not None and not self.df_raw.empty:
            raw = self._normalize_columns(self.df_raw.copy())
            raw["IR Size"] = pd.to_numeric(raw["IR Size"], errors="coerce")
            raw["R395"] = pd.to_numeric(raw["R395"], errors="coerce")
            raw["R530"] = pd.to_numeric(raw["R530"], errors="coerce")
            raw = raw.dropna(subset=["IR Size", "R395", "R530"]).copy()

            if self.v_raw395.get():
                self.ax.scatter(raw["IR Size"], raw["R395"].clip(0, 100),
                                s=self.pt_raw_size, alpha=self.pt_raw_alpha,
                                edgecolors="none" if self.pt_raw_edge == 0 else None,
                                linewidths=self.pt_raw_edge, label="Raw R395")
                any_drawn = True

            if self.v_raw530.get():
                self.ax.scatter(raw["IR Size"], raw["R530"].clip(0, 100),
                                s=self.pt_raw_size, alpha=self.pt_raw_alpha,
                                edgecolors="none" if self.pt_raw_edge == 0 else None,
                                linewidths=self.pt_raw_edge, label="Raw R530")
                any_drawn = True

        if self.df_step6 is not None and not self.df_step6.empty:
            s6 = self.df_step6.copy()
            s6["ir_size"] = pd.to_numeric(s6["ir_size"], errors="coerce")
            s6["ft_r395"] = pd.to_numeric(s6["ft_r395"], errors="coerce")
            s6["ft_r530"] = pd.to_numeric(s6["ft_r530"], errors="coerce")
            s6 = s6.dropna(subset=["ir_size", "ft_r395", "ft_r530"]).copy()

            if self.v_s6_395.get():
                self.ax.scatter(s6["ir_size"], s6["ft_r395"].clip(0, 100),
                                s=self.pt_s6_size, alpha=self.pt_s6_alpha,
                                edgecolors="none" if self.pt_s6_edge == 0 else None,
                                linewidths=self.pt_s6_edge, label="Filter R395")
                any_drawn = True

            if self.v_s6_530.get():
                self.ax.scatter(s6["ir_size"], s6["ft_r530"].clip(0, 100),
                                s=self.pt_s6_size, alpha=self.pt_s6_alpha,
                                edgecolors="none" if self.pt_s6_edge == 0 else None,
                                linewidths=self.pt_s6_edge, label="Filter R530")
                any_drawn = True

        if self.df_step8 is not None and not self.df_step8.empty:
            s8 = self.df_step8
            if self.v_lim395.get():
                self.ax.plot(s8["IR Size"], s8["Limit_395"],
                             linewidth=self.limit_linewidth, alpha=self.limit_alpha, label="Limit_395")
                any_drawn = True
            if self.v_lim530.get():
                self.ax.plot(s8["IR Size"], s8["Limit_530"],
                             linewidth=self.limit_linewidth, alpha=self.limit_alpha, label="Limit_530")
                any_drawn = True

        if (self.df_step8 is not None and not self.df_step8.empty) and (self.hw is not None):
            x = self.hw["x"]

            if self.v_hw_up395.get():
                self.ax.plot(x, self.hw["up395"], linewidth=self.hw_linewidth, alpha=self.hw_alpha, label="HW Up_395")
                any_drawn = True
            if self.v_hw_lo395.get():
                self.ax.plot(x, self.hw["lo395"], linewidth=self.hw_linewidth, alpha=self.hw_alpha, label="HW Lo_395")
                any_drawn = True
            if self.v_hw_up530.get():
                self.ax.plot(x, self.hw["up530"], linewidth=self.hw_linewidth, alpha=self.hw_alpha, label="HW Up_530")
                any_drawn = True
            if self.v_hw_lo530.get():
                self.ax.plot(x, self.hw["lo530"], linewidth=self.hw_linewidth, alpha=self.hw_alpha, label="HW Lo_530")
                any_drawn = True

        if not any_drawn:
            self.ax.text(0.5, 0.5, "No series selected", ha="center", va="center",
                         transform=self.ax.transAxes)

        self.ax.legend(loc="best", fontsize=8)
        self.fig.tight_layout()
        self.canvas.draw()

    # -------------------------------------------------
    # STEP0 : Raw Load
    # -------------------------------------------------
    def load_csv(self):
        path = filedialog.askopenfilename(title="Select Raw CSV", filetypes=[("CSV files", "*.csv")])
        if not path:
            return

        try:
            #df = pd.read_csv(path, encoding="utf-8-sig")
            encodings = ["utf-8-sig", "utf-8", "cp949", "euc-kr", "utf-16"]

            df = None

            for enc in encodings:
                try:
                    df = pd.read_csv(path, encoding=enc)
                    print(f"CSV loaded with encoding: {enc}")
                    break

                except Exception:
                    continue

            if df is None:
                raise ValueError("지원하지 않는 CSV 인코딩입니다.")

            if len(df.columns) == 0:
                raise ValueError("헤더가 없습니다.")
            if all(str(col).strip() == "" for col in df.columns):
                raise ValueError("헤더가 공란입니다.")

            self.df_raw = df
            self.df_step1 = self.df_step2 = self.df_step3 = None
            self.df_step4 = self.df_step5 = self.df_step6 = None
            self.df_step7 = self.df_step8 = self.df_step8_base = None
            self.file_path = path

            self.file_label.config(text=f"Loaded:\n{os.path.basename(path)}")

            self.v_s6_395.set(False)
            self.v_s6_530.set(False)
            self.v_lim395.set(False)
            self.v_lim530.set(False)

            self.v_hw_up395.set(False)
            self.v_hw_lo395.set(False)
            self.v_hw_up530.set(False)
            self.v_hw_lo530.set(False)

            self.redraw_plot()

        except Exception as e:
            messagebox.showerror("Load Error", str(e))

    # -------------------------------------------------
    # STEP1~STEP8
    # -------------------------------------------------
    def run_step8_all(self):
        if self.df_raw is None:
            messagebox.showwarning("Warning", "먼저 Raw CSV를 로드하세요.")
            return

        try:
            df = self.df_raw.copy()

            cols = set(df.columns)
            if {"X", "Y1", "Y2"}.issubset(cols) and not {"IR Size", "R395", "R530"}.issubset(cols):
                df = df.rename(columns={"X": "IR Size", "Y1": "R395", "Y2": "R530"})
            elif not {"IR Size", "R395", "R530"}.issubset(cols):
                messagebox.showerror("Run Error",
                                     "STEP1을 하려면 컬럼이 필요합니다.\n"
                                     "필요: IR Size, R395, R530 (또는 X, Y1, Y2)")
                return

            df["IR Size"] = pd.to_numeric(df["IR Size"], errors="coerce")
            df["R395"] = pd.to_numeric(df["R395"], errors="coerce")
            df["R530"] = pd.to_numeric(df["R530"], errors="coerce")

            c395 = (df["R395"] >= self.r395_min) & (df["R395"] <= self.r395_max)
            c530 = (df["R530"] >= self.r530_min) & (df["R530"] <= self.r530_max)
            step1 = df.loc[c395 & c530, ["IR Size", "R395", "R530"]].dropna().sort_values("IR Size").reset_index(drop=True)
            self.df_step1 = step1

            if step1.empty:
                self.df_step2 = self.df_step3 = self.df_step4 = None
                self.df_step5 = self.df_step6 = None
                self.df_step7 = self.df_step8 = self.df_step8_base = None
                messagebox.showinfo("Run", "STEP1 결과가 0개입니다. (리밋 통과 데이터 없음)")
                self.redraw_plot()
                return

            step1_work = step1.copy()
            cut_res = pd.cut(step1_work["IR Size"], bins=self.bin_edges, right=False,
                             include_lowest=True, labels=False)
            step1_work["IR__idx"] = cut_res
            step1_work = step1_work.dropna(subset=["IR__idx"]).copy()
            step1_work["IR__idx"] = step1_work["IR__idx"].astype(int) + 1

            med = (step1_work.groupby("IR__idx")[["R395", "R530"]]
                   .median()
                   .rename(columns={"R395": "r395_median", "R530": "r530_median"})
                   .reset_index())

            step2_full = step1_work.merge(med, on="IR__idx", how="left")
            self.df_step2 = step2_full[["IR__idx", "r395_median", "r530_median"]].reset_index(drop=True)

            step2_full["e395"] = step2_full["R395"] - step2_full["r395_median"]
            step2_full["e530"] = step2_full["R530"] - step2_full["r530_median"]

            g = step2_full.groupby("IR__idx")
            step2_full["median_e395"] = g["e395"].transform("median")
            step2_full["median_e530"] = g["e530"].transform("median")
            self.df_step3 = step2_full[["e395", "e530", "median_e395", "median_e530"]].reset_index(drop=True)

            step2_full["abs_dev395"] = (step2_full["e395"] - step2_full["median_e395"]).abs()
            step2_full["abs_dev530"] = (step2_full["e530"] - step2_full["median_e530"]).abs()
            step2_full["MAD395"] = g["abs_dev395"].transform("median")
            step2_full["MAD530"] = g["abs_dev530"].transform("median")
            step2_full["sigma395"] = step2_full["MAD395"] * 1.4826
            step2_full["sigma530"] = step2_full["MAD530"] * 1.4826
            self.df_step4 = step2_full[["MAD395", "MAD530", "sigma395", "sigma530"]].reset_index(drop=True)

            sigma395 = step2_full["sigma395"]
            sigma530 = step2_full["sigma530"]
            step2_full["z395"] = (step2_full["e395"] - step2_full["median_e395"]) / sigma395.where(sigma395 != 0)
            step2_full["z530"] = (step2_full["e530"] - step2_full["median_e530"]) / sigma530.where(sigma530 != 0)
            self.df_step5 = step2_full[["z395", "z530"]].reset_index(drop=True)

            k = float(self.k)
            cond = (step2_full["z395"].notna() & step2_full["z530"].notna() &
                    (step2_full["z395"].abs() <= k) & (step2_full["z530"].abs() <= k))

            step6 = step2_full.loc[cond, ["IR Size", "R395", "R530"]].copy()
            step6 = step6.rename(columns={"IR Size": "ir_size", "R395": "ft_r395", "R530": "ft_r530"})
            self.df_step6 = step6.reset_index(drop=True)

            if self.df_step6.empty:
                self.df_step7 = pd.DataFrame(columns=["Bin ID", "q97_395", "q97_530"])
                self.df_step8_base = pd.DataFrame(columns=["IR Size", "Limit_395", "Limit_530"])
                self.df_step8 = pd.DataFrame(columns=["IR Size", "Limit_395", "Limit_530"])
            else:
                df6 = self.df_step6.copy()
                df6["ir_size"] = pd.to_numeric(df6["ir_size"], errors="coerce")
                df6["ft_r395"] = pd.to_numeric(df6["ft_r395"], errors="coerce")
                df6["ft_r530"] = pd.to_numeric(df6["ft_r530"], errors="coerce")

                pct_by_bin = {1: 0.30, 2: 0.60}
                for b in range(3, len(self.bin_edges)):
                    pct_by_bin[b] = 0.97

                rows = []
                for i in range(len(self.bin_edges) - 1):
                    bin_id = i + 1
                    lo = self.bin_edges[i]
                    hi_excl = self.bin_edges[i + 1]
                    p = pct_by_bin.get(bin_id, 0.97)

                    if bin_id == 13:
                        mask = (df6["ir_size"] >= lo) & (df6["ir_size"] <= 1000)
                    else:
                        mask = (df6["ir_size"] >= lo) & (df6["ir_size"] < hi_excl)

                    v395 = df6.loc[mask, "ft_r395"].dropna()
                    v530 = df6.loc[mask, "ft_r530"].dropna()

                    q395 = v395.quantile(p, interpolation="linear") if len(v395) else pd.NA
                    q530 = v530.quantile(p, interpolation="linear") if len(v530) else pd.NA

                    rows.append({"Bin ID": bin_id, "q97_395": q395, "q97_530": q530})

                self.df_step7 = pd.DataFrame(rows).sort_values("Bin ID").reset_index(drop=True)
                s7 = self.df_step7.copy()
                s7["mid"] = self.bin_mid

                v395 = s7.dropna(subset=["q97_395"])[["mid", "q97_395"]].sort_values("mid")
                v530 = s7.dropna(subset=["q97_530"])[["mid", "q97_530"]].sort_values("mid")

                x_full = np.arange(1, 1001)

                if len(v395) >= 2:
                    lim395 = np.interp(x_full, v395["mid"].to_numpy(), v395["q97_395"].to_numpy())
                elif len(v395) == 1:
                    lim395 = np.full_like(x_full, float(v395["q97_395"].iloc[0]), dtype=float)
                else:
                    lim395 = np.full_like(x_full, np.nan, dtype=float)

                if len(v530) >= 2:
                    lim530 = np.interp(x_full, v530["mid"].to_numpy(), v530["q97_530"].to_numpy())
                elif len(v530) == 1:
                    lim530 = np.full_like(x_full, float(v530["q97_530"].iloc[0]), dtype=float)
                else:
                    lim530 = np.full_like(x_full, np.nan, dtype=float)

                self.df_step8_base = pd.DataFrame({"IR Size": x_full, "Limit_395": lim395, "Limit_530": lim530})
                self.apply_step8_offset_and_redraw()

            self.v_s6_395.set(True)
            self.v_s6_530.set(True)
            self.v_lim395.set(True)
            self.v_lim530.set(True)

            self.redraw_plot()

            self.report_up_lo_criteria_violation_ir_sizes()

            messagebox.showinfo(
                "Run Done",
                f"STEP1 rows: {len(self.df_step1)}\n"
                f"STEP6 rows (k={k}): {len(self.df_step6)}\n"
                f"STEP7 bins: {len(self.df_step7)}\n"
                f"STEP8 curve rows: {len(self.df_step8)}\n"
                f"Offset 395: {self.offset395.get()} / Offset 530: {self.offset530.get()}\n"
                f"Final clip 395: [{self.limit395_min}, {self.limit395_max}] / "
                f"530: [{self.limit530_min}, {self.limit530_max}]"
            )

        except Exception as e:
            self.df_step1 = self.df_step2 = self.df_step3 = None
            self.df_step4 = self.df_step5 = self.df_step6 = None
            self.df_step7 = self.df_step8 = self.df_step8_base = None
            messagebox.showerror("Run Error", str(e))

    def save_all(self):
        if self.df_raw is None:
            messagebox.showwarning("Warning", "먼저 Raw CSV를 로드하세요.")
            return
        if self.df_step8 is None:
            messagebox.showwarning("Warning", "먼저 Calculate(Run STEP8)을 실행하세요.")
            return

        self.apply_step8_offset_and_redraw()

        save_path = filedialog.asksaveasfilename(
            title="Save CSV",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")]
        )
        if not save_path:
            return

        try:
            raw = self.df_raw.reset_index(drop=True)
            step8 = self.df_step8.reset_index(drop=True)

            step8_odd = self.get_step8_odd_only().reset_index(drop=True)

            step8_odd["Limit_395"] = pd.to_numeric(step8_odd["Limit_395"], errors="coerce")
            step8_odd["Limit_530"] = pd.to_numeric(step8_odd["Limit_530"], errors="coerce")

            v395 = step8_odd["Limit_395"].fillna(0).to_numpy(float)
            v530 = step8_odd["Limit_530"].fillna(0).to_numpy(float)

            step8_odd["Limit_395"] = np.floor(v395 * 10.0 + 1e-9).astype("int64")
            step8_odd["Limit_530"] = np.floor(v530 * 10.0 + 1e-9).astype("int64")

            step8_odd = step8_odd.rename(columns={
                "IR Size": "Odd_IR Size",
                "Limit_395": "Odd_Limit_395",
                "Limit_530": "Odd_Limit_530",
            })

            sep_len = max(len(raw), len(step8), len(step8_odd))

            def pad_df(df: pd.DataFrame) -> pd.DataFrame:
                if len(df) >= sep_len:
                    return df
                add = pd.DataFrame({c: [""] * (sep_len - len(df)) for c in df.columns})
                return pd.concat([df, add], axis=0, ignore_index=True)

            raw_p = pad_df(raw)
            s8_p = pad_df(step8)
            odd_p = pad_df(step8_odd)

            sep1 = pd.DataFrame({"": [""] * sep_len})
            sep2 = pd.DataFrame({" ": [""] * sep_len})

            out = pd.concat([raw_p, sep1, s8_p, sep2, odd_p], axis=1)
            out.to_csv(save_path, index=False, encoding="utf-8-sig")

            base, _ = os.path.splitext(save_path)
            img_path = base + ".png"
            self.fig.savefig(img_path, dpi=200, bbox_inches="tight")

            messagebox.showinfo("Save Complete", f"Saved CSV:\n{save_path}\n\nSaved Plot:\n{img_path}")

        except Exception as e:
            messagebox.showerror("Save Error", str(e))

    def build_ratio_write_values_1000(self):
        """
        STEP8(오프셋 반영된 self.df_step8) 기준
        odd 395 500개 + odd 530 500개 => 총 1000 regs (int, x10)
        """
        if self.df_step8 is None or self.df_step8.empty:
            raise ValueError("STEP8 데이터가 없습니다. 먼저 Calculate 하세요.")

        step8_odd = self.get_step8_odd_only().reset_index(drop=True)
        if len(step8_odd) != 500:
            raise ValueError(f"odd step8 개수 오류: {len(step8_odd)} (정상 500)")

        v395 = pd.to_numeric(step8_odd["Limit_395"], errors="coerce").fillna(0).to_numpy(float)
        v530 = pd.to_numeric(step8_odd["Limit_530"], errors="coerce").fillna(0).to_numpy(float)

        odd395_i = np.floor(v395 * 10.0 + 1e-9).astype(np.int64)
        odd530_i = np.floor(v530 * 10.0 + 1e-9).astype(np.int64)

        values_1000 = np.concatenate([odd395_i, odd530_i]).astype(np.int64).tolist()
        if len(values_1000) != 1000:
            raise ValueError(f"values_1000 길이 오류: {len(values_1000)} (정상 1000)")
        return values_1000
     
    def write_ratio_limits_fc41(self, start_addr=254):
        """
        start_addr=254 (TRIPLE_IR_REL_RATIO_395_SIZE_1)
        총 1000 regs 80 regs씩 FC=0x41로 전송
        """
        if not self.conn_state or self.client is None:
            messagebox.showwarning("Write", "먼저 Connect 하세요.")
            return

        self.apply_step8_offset_and_redraw()

        try:
            values_1000 = self.build_ratio_write_values_1000()
        except Exception as e:
            messagebox.showerror("Write", str(e))
            return

        total = len(values_1000)  # 1000
        cur_addr = int(start_addr)
        sent = 0
        chunk_idx = 0
        chunks_total = (total + MAX_WRITE_REG - 1) // MAX_WRITE_REG

        while sent < total:
            chunk_idx += 1
            to_send = min(MAX_WRITE_REG, total - sent)
            part = values_1000[sent:sent + to_send]

            # 진행 출력
            self.log_msg(f"[{chunk_idx}/{chunks_total}] send addr={cur_addr}, qty={to_send} "
                        f"(sent={sent}/{total}, remain={total - sent})")

            # (선택) 데이터 앞/뒤 몇 개만 미리보기
            self.log_msg(f"    data preview: {part[:5]} ... {part[-5:]}")

            req = WriteMultipleRatioLmtRequest(address=cur_addr, values=part, device_id=self.slave_id)
            rr = self.client.execute(False, req)

            # 응답 체크
            if rr is None or (hasattr(rr, "isError") and rr.isError()):
                self.log_msg(f"[{chunk_idx}/{chunks_total}] FAIL resp={rr}")
                messagebox.showerror("Write Failed", f"FC41 write error\naddr={cur_addr}, qty={to_send}\nresp={rr}")
                return

            # 응답 검증 강화
            if hasattr(rr, "address") and int(rr.address) != int(cur_addr):
                self.log_msg(f"[{chunk_idx}/{chunks_total}] FAIL addr mismatch sent={cur_addr}, resp={rr.address}")
                messagebox.showerror("Write Failed", f"FC41 addr mismatch\nsent={cur_addr}\nresp={rr.address}")
                return
            if hasattr(rr, "count") and int(rr.count) != int(to_send):
                self.log_msg(f"[{chunk_idx}/{chunks_total}] FAIL count mismatch sent={to_send}, resp={rr.count}")
                messagebox.showerror("Write Failed", f"FC41 count mismatch\nsent={to_send}\nresp={rr.count}")
                return

            self.log_msg(f"[{chunk_idx}/{chunks_total}] OK  resp_addr={getattr(rr,'address',None)} resp_qty={getattr(rr,'count',None)}")

            cur_addr += to_send
            sent += to_send

        self.log_msg("=" * 60)
        self.log_msg(f"[FC41 WRITE DONE] start={start_addr}, total_regs={total}, chunks={chunks_total}")
        self.log_msg("=" * 60)

        messagebox.showinfo("Write", f"FC41 write OK\nStart={start_addr}\nTotalRegs={total}\nChunk={MAX_WRITE_REG}")
    # =========================================================
    # Modbus Toggle Connect (FW Version Check)
    # =========================================================
    def toggle_connection(self):

        # -----------------------------
        # Disconnect
        # -----------------------------
        if self.conn_state:
            try:
                if self.client:
                    self.client.close()
            except Exception:
                pass

            self.client = None
            self.conn_state = False
            self.btn_toggle.config(text="Connect")
            self.fw_version_var.set("FW Ver: ___")
            messagebox.showinfo("Disconnect", "Disconnected")
            return
        

        # -----------------------------
        # Connect
        # -----------------------------
        if not self.mb_com.get().strip():
            messagebox.showwarning("Connect", "[통신설정] 에서 COM Port를 선택하세요.")
            return

        try:
            parity_map = {
                "None": "N",
                "Even": "E",
                "Odd": "O"
            }
            parity_val = parity_map.get(self.mb_parity.get(), "N")

            try:
                from pymodbus import FramerType
                framer_arg = {"framer": FramerType.RTU}
            except Exception:
                framer_arg = {"method": "rtu"}

            self.client = ModbusSerialClient(
                port=self.mb_com.get(),
                baudrate=int(self.mb_baud.get()),
                parity=parity_val,
                stopbits=int(self.mb_stopbits.get()),
                bytesize=int(self.mb_bytesize.get()),
                timeout=float(self.mb_timeout.get()),
                **framer_arg
            )

            if not self.client.connect():
                raise Exception("Port open failed")

            # =====================================================
            # (추가) 커스텀 FC=0x41 등록 (pymodbus 3.x 핵심)
            # - request/response 둘 다 등록해두면 decode 안정적
            # =====================================================
            try:
                self.client.register(WriteMultipleRatioLmtRequest)
                self.client.register(WriteMultipleRatioLmtResponse)
            except Exception:
                # 일부 버전에서 register API가 다를 수 있어 방어
                # (그래도 대부분 3.x에서는 위 register가 정상)
                pass

            # ------------------------------------------------
            # FW_VERSION = Input Register 0
            # ------------------------------------------------
            try:
                rr1 = self.client.read_input_registers(
                    address=0,
                    count=1,
                    device_id=self.slave_id
                )
            except TypeError:
                rr1 = self.client.read_input_registers(
                    address=0,
                    count=1,
                    unit=self.slave_id
                )

            if rr1 is None or rr1.isError():
                raise Exception("FW_VERSION read fail")

            fw_ver = rr1.registers[0]

            # ------------------------------------------------
            # FW_SUB_VERSION = Input Register 64
            # ------------------------------------------------
            try:
                rr2 = self.client.read_input_registers(
                    address=64,
                    count=1,
                    device_id=self.slave_id
                )
            except TypeError:
                rr2 = self.client.read_input_registers(
                    address=64,
                    count=1,
                    unit=self.slave_id
                )

            if rr2 is None or rr2.isError():
                raise Exception("FW_SUB_VERSION read fail")

            fw_sub = rr2.registers[0]

            self.conn_state = True
            self.btn_toggle.config(text="Disconnect")
            self.fw_version_var.set(f"FW: {fw_ver}_{fw_sub}")

        except Exception as e:
            try:
                if self.client:
                    self.client.close()
            except Exception:
                pass

            self.client = None
            self.conn_state = False
            self.btn_toggle.config(text="Connect")

            messagebox.showerror("Connect Failed", str(e))


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()