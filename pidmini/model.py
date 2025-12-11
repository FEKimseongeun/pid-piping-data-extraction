import os
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from . import cfg

# TensorFlow 사용 비활성화 (PyTorch만 사용)
os.environ["USE_TF"] = "0"
os.environ["USE_TORCH"] = "1"

def load_device():
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")

def load_tokenizer():
    os.environ["TOKENIZERS_PARALLELISM"] = cfg.TOKENIZERS_PARALLELISM
    return AutoTokenizer.from_pretrained(
        cfg.MODEL_DIR, local_files_only=True, use_fast=cfg.USE_FAST_TOKENIZER
    )

def load_model(num_labels: int):
    device = load_device()
    model = AutoModelForSequenceClassification.from_pretrained(
        cfg.MODEL_DIR, num_labels=num_labels, local_files_only=True
    )
    model.to(device).eval()
    return model, device
