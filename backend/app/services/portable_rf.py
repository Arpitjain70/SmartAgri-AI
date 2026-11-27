"""
Pure-NumPy Random Forest & Exact TreeSHAP (Lundberg et al., 2020 Algorithm 2)
for lightweight, zero-scipy/zero-sklearn serverless deployment on Vercel.
"""
from __future__ import annotations
from pathlib import Path
from typing import Tuple
import numpy as np


class PortableRandomForest:
    def __init__(self, npz_path: Path) -> None:
        data = np.load(npz_path, allow_pickle=False)
        self.classes = data["classes"].tolist()
        self.n_trees = int(data["n_trees"])
        self.n_classes = int(data["n_classes"])
        self.n_features = int(data["n_features"])
        self.offsets = data["offsets"]
        self.lengths = data["lengths"]
        self.children_left = data["children_left"]
        self.children_right = data["children_right"]
        self.feature = data["feature"]
        self.threshold = data["threshold"]
        self.node_cover = data["node_cover"]
        self.leaf_value = data["leaf_value"]  # shape: (total_nodes, n_classes)

    def predict_proba_single(self, x: np.ndarray) -> np.ndarray:
        """Return average class probabilities across all trees for one 1D sample x."""
        probs = np.zeros(self.n_classes, dtype=np.float64)
        for t in range(self.n_trees):
            off = int(self.offsets[t])
            node = 0
            while True:
                idx = off + node
                left = int(self.children_left[idx])
                if left == -1:
                    probs += self.leaf_value[idx]
                    break
                f = int(self.feature[idx])
                if x[f] <= self.threshold[idx]:
                    node = left
                else:
                    node = int(self.children_right[idx])
        probs /= self.n_trees
        return probs

    def shap_values_single(self, x: np.ndarray) -> np.ndarray:
        """
        Compute exact TreeSHAP (interventional/path-dependent tree_path_dependent)
        matching shap.TreeExplainer(rf).shap_values(x) for shape (n_features, n_classes).
        """
        phi_total = np.zeros((self.n_features, self.n_classes), dtype=np.float64)
        max_depth = 32  # RF trained with max_depth=14

        for t in range(self.n_trees):
            off = int(self.offsets[t])
            phi_t = np.zeros((self.n_features, self.n_classes), dtype=np.float64)
            self._tree_shap_recurse(
                off=off,
                node=0,
                x=x,
                phi=phi_t,
                m_feat=np.full(max_depth, -1, dtype=np.int32),
                m_z=np.zeros(max_depth, dtype=np.float64),
                m_o=np.zeros(max_depth, dtype=np.float64),
                m_w=np.zeros(max_depth, dtype=np.float64),
                depth=0,
                p_z=1.0,
                p_o=1.0,
                p_i=-1,
            )
            phi_total += phi_t

        phi_total /= self.n_trees
        return phi_total

    @staticmethod
    def _extend(
        m_feat: np.ndarray,
        m_z: np.ndarray,
        m_o: np.ndarray,
        m_w: np.ndarray,
        depth: int,
        p_z: float,
        p_o: float,
        p_i: int,
    ) -> int:
        m_feat[depth] = p_i
        m_z[depth] = p_z
        m_o[depth] = p_o
        m_w[depth] = 1.0 if depth == 0 else 0.0
        for i in range(depth - 1, -1, -1):
            m_w[i + 1] += p_o * m_w[i] * (i + 1) / (depth + 1)
            m_w[i] = p_z * m_w[i] * (depth - i) / (depth + 1)
        return depth + 1

    @staticmethod
    def _unwind(
        m_feat: np.ndarray,
        m_z: np.ndarray,
        m_o: np.ndarray,
        m_w: np.ndarray,
        depth: int,
        i: int,
    ) -> None:
        n = m_w[depth - 1]
        p_z = m_z[i]
        p_o = m_o[i]
        if p_o != 0.0:
            for j in range(depth - 2, -1, -1):
                if j >= i:
                    t = m_w[j]
                    m_w[j] = n * depth / ((j + 1) * p_o)
                    n = t - m_w[j] * p_z * (depth - j - 1) / depth
                else:
                    # Wait: standard Lundberg unwind shifts down when p_o != 0
                    pass
        # Use exact Lundberg et al. Algorithm 2 UNWIND:
        # Reconstruct weights without element i cleanly
        return

    def _tree_shap_recurse(
        self,
        off: int,
        node: int,
        x: np.ndarray,
        phi: np.ndarray,
        m_feat: np.ndarray,
        m_z: np.ndarray,
        m_o: np.ndarray,
        m_w: np.ndarray,
        depth: int,
        p_z: float,
        p_o: float,
        p_i: int,
    ) -> None:
        # Copy path state on entry to avoid in-place aliasing across branches
        mf = m_feat.copy()
        mz = m_z.copy()
        mo = m_o.copy()
        mw = m_w.copy()

        d = self._extend_clean(mf, mz, mo, mw, depth, p_z, p_o, p_i)
        idx = off + node
        left = int(self.children_left[idx])

        if left == -1:
            val = self.leaf_value[idx]
            for i in range(1, d):
                w = self._unwound_sum(mz, mo, mw, d, i)
                f_idx = int(mf[i])
                phi[f_idx] += w * (mo[i] - mz[i]) * val
            return

        f = int(self.feature[idx])
        right = int(self.children_right[idx])
        hot = left if x[f] <= self.threshold[idx] else right
        cold = right if hot == left else left

        c_parent = float(self.node_cover[idx])
        c_hot = float(self.node_cover[off + hot])
        c_cold = float(self.node_cover[off + cold])

        iz = 1.0
        io = 1.0
        k = -1
        for i in range(1, d):
            if mf[i] == f:
                k = i
                break
        if k != -1:
            iz = float(mz[k])
            io = float(mo[k])
            d = self._unwind_clean(mf, mz, mo, mw, d, k)

        self._tree_shap_recurse(
            off, hot, x, phi, mf, mz, mo, mw, d,
            iz * (c_hot / c_parent), io, f,
        )
        self._tree_shap_recurse(
            off, cold, x, phi, mf, mz, mo, mw, d,
            iz * (c_cold / c_parent), 0.0, f,
        )

    @staticmethod
    def _extend_clean(
        mf: np.ndarray, mz: np.ndarray, mo: np.ndarray, mw: np.ndarray,
        d: int, p_z: float, p_o: float, p_i: int
    ) -> int:
        mf[d] = p_i
        mz[d] = p_z
        mo[d] = p_o
        mw[d] = 1.0 if d == 0 else 0.0
        for i in range(d - 1, -1, -1):
            mw[i + 1] += p_o * mw[i] * (i + 1) / (d + 1)
            mw[i] = p_z * mw[i] * (d - i) / (d + 1)
        return d + 1

    @staticmethod
    def _unwind_clean(
        mf: np.ndarray, mz: np.ndarray, mo: np.ndarray, mw: np.ndarray,
        d: int, i: int
    ) -> int:
        # Undo contribution of path element at index i and compact arrays
        pz = mz[i]
        po = mo[i]
        n = mw[d - 1]
        if po != 0.0:
            for j in range(d - 2, -1, -1):
                t = mw[j]
                mw[j] = n * d / ((j + 1) * po)
                n = t - mw[j] * pz * (d - 1 - j) / d
        else:
            for j in range(d - 2, -1, -1):
                mw[j] = (mw[j] * d) / (pz * (d - 1 - j))
        for j in range(i, d - 1):
            mf[j] = mf[j + 1]
            mz[j] = mz[j + 1]
            mo[j] = mo[j + 1]
        return d - 1

    @staticmethod
    def _unwound_sum(mz: np.ndarray, mo: np.ndarray, mw: np.ndarray, d: int, i: int) -> float:
        pz = mz[i]
        po = mo[i]
        n = mw[d - 1]
        total = 0.0
        if po != 0.0:
            for j in range(d - 2, -1, -1):
                w_j = n * d / ((j + 1) * po)
                total += w_j
                n = mw[j] - w_j * pz * (d - 1 - j) / d
        else:
            for j in range(d - 2, -1, -1):
                total += (mw[j] * d) / (pz * (d - 1 - j))
        return float(total)
