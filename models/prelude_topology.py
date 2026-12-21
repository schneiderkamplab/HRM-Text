"""Keep the original global pack partition across 16-rank / 8-rank resumes."""
from copy import copy


def virtual_packs(sampler, physical_world, start_index=0):
    if sampler.num_replicas % physical_world or not 0 <= sampler.rank < physical_world:
        raise ValueError('Invalid virtual packing topology')
    streams = []
    for rank in range(sampler.rank, sampler.num_replicas, physical_world):
        other = copy(sampler)
        other.rank = rank
        streams.append(other.iter_with_info(start_index=start_index))
    for packs in zip(*streams, strict=True):
        boundary = packs[0][1]
        if any(info != boundary for _, info in packs):
            raise RuntimeError('Virtual pack streams disagree on the global cursor')
        for i, (indices, info) in enumerate(packs):
            yield indices, {**info, 'virtual_microbatch_last': i == len(packs) - 1}
