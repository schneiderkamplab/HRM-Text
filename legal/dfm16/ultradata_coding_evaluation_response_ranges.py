"""Verify held-out coding evaluation statements in the stored UltraData responses."""
from build import HERE
from ultradata_coding_evaluation import reference_fields
from ultradata_math_response_ranges import verify_ranges


if __name__=='__main__':
    originals,_ = reference_fields()
    verify_ranges('ultradata-coding-evaluation-responses.json.gz',originals,
                  HERE/'ultradata-coding-evaluation-response-ranges.json.gz')
