package domain

// Promote before arithmetic so even the product of two int32 values fits.
func Add(a, b int32) int64      { return int64(a) + int64(b) }
func Multiply(a, b int32) int64 { return int64(a) * int64(b) }
