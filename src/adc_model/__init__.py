"""Configurable ADC behavioral model and testbench analysis."""

from adc_model.config import AdcConfig, AdcNoiseConfig
from adc_model.dynamic import DynamicMetrics, HarmonicTone, compute_dynamic_metrics
from adc_model.flash import FlashConfig, simulate_flash_dynamic, simulate_flash_static
from adc_model.lc_adc import LcAdcConfig, simulate_lc_adc_dynamic, simulate_lc_adc_static
from adc_model.model import simulate_dynamic, simulate_static
from adc_model.pipeline import PipelineConfig, simulate_pipeline_dynamic, simulate_pipeline_static
from adc_model.report import SUMMARY_FILENAME, SimulationReport, write_report, write_simulation_summary
from adc_model.sar import SarConfig, simulate_sar_dynamic, simulate_sar_static
from adc_model.sigma_delta import (
    SigmaDeltaConfig,
    compute_sigma_delta_metrics,
    simulate_sigma_delta_dynamic,
    sinc_decimate,
)
from adc_model.static import StaticLinearity, compute_inl_dnl

__all__ = [
    "AdcConfig",
    "AdcNoiseConfig",
    "DynamicMetrics",
    "FlashConfig",
    "HarmonicTone",
    "LcAdcConfig",
    "PipelineConfig",
    "SUMMARY_FILENAME",
    "SarConfig",
    "SigmaDeltaConfig",
    "SimulationReport",
    "StaticLinearity",
    "compute_dynamic_metrics",
    "compute_inl_dnl",
    "compute_sigma_delta_metrics",
    "simulate_dynamic",
    "simulate_flash_dynamic",
    "simulate_flash_static",
    "simulate_lc_adc_dynamic",
    "simulate_lc_adc_static",
    "simulate_pipeline_dynamic",
    "simulate_pipeline_static",
    "simulate_sar_dynamic",
    "simulate_sar_static",
    "simulate_sigma_delta_dynamic",
    "simulate_static",
    "sinc_decimate",
    "write_report",
    "write_simulation_summary",
]
