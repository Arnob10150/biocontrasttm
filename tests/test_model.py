import numpy as np
import pytest
import torch

from src.modeling.biocontrasttm import ces, terms
from src.modeling.contrastive_head import batches, head, loss, neighbourhood
from src.modeling.encoder import encode


def test_loss():
    net = head([768, 512, 128])
    z = torch.nn.functional.normalize(net(torch.randn(8, 768)))
    assert torch.allclose(z.norm(dim=1), torch.ones(8))
    loss(z, 4, 0.05).backward()
    assert all(torch.isfinite(p.grad).all() for p in net.parameters())
    with pytest.raises(ValueError):
        batches(None, "bridge", 1)


def test_neighbourhood():
    x = torch.nn.functional.normalize(torch.randn(8, 16))
    assert neighbourhood(x, x).abs() < 1e-6
    collapsed = torch.nn.functional.normalize(torch.ones(8, 16))
    assert neighbourhood(collapsed, x) > 0.1


def test_ces():
    assert (
        "kidney plasma"
        not in terms(np.array(["renal kidney", "plasma tissue"]), np.array([0, 0]))[0]
    )
    assert ces([1, 2, 2, 3], ["Pharma"] * 2 + ["Natural"] * 2) == {1: 1, 2: 0, 3: -1}
    assert terms(np.array(["brain tissue", "renal tissue"]), np.array([0, 1]))[0]


def test_encoder(tmp_path):
    x = encode(["brain tissue"] * 130, "test", tmp_path, True)
    assert isinstance(x, np.memmap) and np.allclose(
        np.linalg.norm(x.astype(float), axis=1), 1, atol=0.001
    )
    assert np.array_equal(x, encode(["brain tissue"] * 130, "test", tmp_path, True))
