package domain

import (
	"math"
	"testing"
)

func TestArithmetic(t *testing.T) {
	for _, tc := range []struct {
		a, b         int32
		sum, product int64
	}{
		{0, -1, -1, 0},
		{-3, 7, 4, -21},
		{math.MaxInt32, 1, 1 << 31, math.MaxInt32},
		{math.MinInt32, math.MinInt32, -1 << 32, 1 << 62},
	} {
		if Add(tc.a, tc.b) != tc.sum || Multiply(tc.a, tc.b) != tc.product {
			t.Errorf("unexpected result for %d and %d", tc.a, tc.b)
		}
	}
}
