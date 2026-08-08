from __future__ import annotations

import math
import statistics
from typing import Mapping

from kernel.exceptions import ValidationError

from .discovery_contracts import (
    AnomalyRecord,
    BehavioralCluster,
    BehavioralFeatureVector,
)
from .identity import sha256_json


def euclidean_distance(
    left: Mapping[str, float],
    right: Mapping[str, float],
) -> float:
    left_keys = set(left)
    right_keys = set(right)

    if left_keys != right_keys:
        raise ValidationError(
            "feature vectors must have identical feature names."
        )

    return math.sqrt(
        sum(
            (float(left[name]) - float(right[name])) ** 2
            for name in sorted(left_keys)
        )
    )


def normalize_feature_vectors(
    target_values: Mapping[str, Mapping[str, float]],
) -> tuple[BehavioralFeatureVector, ...]:
    if not target_values:
        raise ValidationError(
            "target_values cannot be empty."
        )

    feature_names = sorted(
        {
            feature_name
            for values in target_values.values()
            for feature_name in values
        }
    )

    if not feature_names:
        raise ValidationError(
            "target_values contain no features."
        )

    for target_id, values in target_values.items():
        if set(values) != set(feature_names):
            raise ValidationError(
                f"target {target_id} does not contain the complete feature set."
            )

    means: dict[str, float] = {}
    standard_deviations: dict[str, float] = {}

    for feature_name in feature_names:
        values = [
            float(target_values[target_id][feature_name])
            for target_id in sorted(target_values)
        ]

        means[feature_name] = statistics.fmean(values)
        standard_deviations[feature_name] = (
            statistics.pstdev(values)
            if len(values) > 1
            else 0.0
        )

    vectors: list[BehavioralFeatureVector] = []

    for target_id in sorted(target_values):
        features = []

        for feature_name in feature_names:
            value = float(
                target_values[target_id][feature_name]
            )
            scale = standard_deviations[feature_name]

            normalized = (
                0.0
                if scale == 0.0
                else (
                    value - means[feature_name]
                ) / scale
            )

            features.append(
                (feature_name, normalized)
            )

        vectors.append(
            BehavioralFeatureVector(
                target_id=target_id,
                features=tuple(features),
            )
        )

    return tuple(vectors)


def build_behavioral_clusters(
    vectors: tuple[BehavioralFeatureVector, ...],
    *,
    distance_threshold: float,
) -> tuple[BehavioralCluster, ...]:
    if distance_threshold < 0:
        raise ValidationError(
            "distance_threshold cannot be negative."
        )
    if not vectors:
        raise ValidationError(
            "clustering requires feature vectors."
        )

    by_target = {
        vector.target_id: vector
        for vector in vectors
    }

    target_ids = sorted(by_target)
    adjacency: dict[str, set[str]] = {
        target_id: set()
        for target_id in target_ids
    }

    for i, left_id in enumerate(target_ids):
        for right_id in target_ids[i + 1:]:
            distance = euclidean_distance(
                by_target[left_id].feature_map,
                by_target[right_id].feature_map,
            )

            if distance <= distance_threshold:
                adjacency[left_id].add(right_id)
                adjacency[right_id].add(left_id)

    visited: set[str] = set()
    components: list[tuple[str, ...]] = []

    for start in target_ids:
        if start in visited:
            continue

        stack = [start]
        component: set[str] = set()

        while stack:
            current = stack.pop()
            if current in visited:
                continue
            visited.add(current)
            component.add(current)
            stack.extend(
                sorted(
                    adjacency[current] - visited,
                    reverse=True,
                )
            )

        components.append(
            tuple(sorted(component))
        )

    clusters: list[BehavioralCluster] = []

    for component in sorted(
        components,
        key=lambda item: item,
    ):
        feature_names = sorted(
            by_target[component[0]].feature_map
        )

        centroid = tuple(
            (
                feature_name,
                statistics.fmean(
                    by_target[target_id].feature_map[
                        feature_name
                    ]
                    for target_id in component
                ),
            )
            for feature_name in feature_names
        )

        seed = {
            "targets": list(component),
            "centroid": [
                [name, value]
                for name, value in centroid
            ],
        }

        clusters.append(
            BehavioralCluster(
                cluster_id=(
                    "CLUSTER-"
                    + sha256_json(seed)[:16].upper()
                ),
                target_ids=component,
                centroid=centroid,
            )
        )

    return tuple(
        sorted(
            clusters,
            key=lambda item: item.cluster_id,
        )
    )


def score_anomalies(
    vectors: tuple[BehavioralFeatureVector, ...],
    *,
    z_threshold: float,
) -> tuple[AnomalyRecord, ...]:
    if z_threshold < 0:
        raise ValidationError(
            "z_threshold cannot be negative."
        )
    if not vectors:
        raise ValidationError(
            "anomaly scoring requires feature vectors."
        )

    feature_names = tuple(
        name
        for name, _ in vectors[0].features
    )

    for vector in vectors:
        if tuple(name for name, _ in vector.features) != feature_names:
            raise ValidationError(
                "feature vectors are not aligned."
            )

    centroid = {
        feature_name: statistics.fmean(
            vector.feature_map[feature_name]
            for vector in vectors
        )
        for feature_name in feature_names
    }

    distances = {
        vector.target_id: euclidean_distance(
            vector.feature_map,
            centroid,
        )
        for vector in vectors
    }

    values = tuple(distances.values())
    mean_distance = statistics.fmean(values)
    sd_distance = (
        statistics.pstdev(values)
        if len(values) > 1
        else 0.0
    )

    records = []

    for target_id in sorted(distances):
        distance = distances[target_id]
        z_score = (
            0.0
            if sd_distance == 0.0
            else (
                distance - mean_distance
            ) / sd_distance
        )

        records.append(
            AnomalyRecord(
                target_id=target_id,
                distance_to_centroid=distance,
                z_score=z_score,
                anomalous=(z_score >= z_threshold),
            )
        )

    return tuple(records)
