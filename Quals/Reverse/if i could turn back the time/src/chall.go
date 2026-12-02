package main

import (
	"bufio"
	"crypto/rand"
	"encoding/binary"
	"encoding/hex"
	"fmt"
	"math/big"
	"os"
	"strings"
)

const (
	packetChallenge = 0xA1
	stageTag        = 1 ^ 0x5A
	coefficientMask uint64 = 0xA5D39E71C42B608F
	polynomialDegree = 5
)

var logicalMagic = [4]byte{'Y', 'N', 'X', '1'}
var magicMask = [4]byte{0x40, 0x58, 0x5F, 0x2F}
var input = bufio.NewReader(os.Stdin)

const (
	encodedLCGA uint64 = 0xA5D39E71C4320682 
	encodedLCGC uint64 = 0xA5D39E71F84593D0
)

func fail(message string) {
	fmt.Fprintln(os.Stdout, message)
	os.Exit(1)
}

func wireMagic() [4]byte {
	var out [4]byte
	for i := range logicalMagic {
		out[i] = logicalMagic[i] ^ magicMask[i]
	}
	return out
}

func randomBelow(p uint64) uint64 {
	v, err := rand.Int(rand.Reader, new(big.Int).SetUint64(p))
	if err != nil {
		fail("The session faded away.")
	}
	return v.Uint64()
}

func randomPrime63() uint64 {
	p, err := rand.Prime(rand.Reader, 63)
	if err != nil {
		fail("The session faded away.")
	}
	return p.Uint64()
}

func mulMod(a, b, p uint64) uint64 {
	x := new(big.Int).SetUint64(a)
	y := new(big.Int).SetUint64(b)
	m := new(big.Int).SetUint64(p)
	return new(big.Int).Mod(new(big.Int).Mul(x, y), m).Uint64()
}

func randomSeed() uint32 {
	var data [4]byte
	if _, err := rand.Read(data[:]); err != nil {
		fail("The session faded away.")
	}
	return binary.BigEndian.Uint32(data[:])
}

func coefficientsFromSeed(seed uint32) []uint64 {
	a := uint32(encodedLCGA ^ coefficientMask)
	c := uint32(encodedLCGC ^ coefficientMask)
	state := seed
	coefficients := make([]uint64, polynomialDegree+1)
	for i := range coefficients {
		state = state*a + c 
		coefficients[i] = uint64(state)
	}
	return coefficients
}

func evaluate(x, p uint64, seed uint32) uint64 {
	coefficients := coefficientsFromSeed(seed)
	value := uint64(0)
	for i := len(coefficients) - 1; i >= 0; i-- {
		value = (mulMod(value, x, p) + coefficients[i]) % p
	}
	return value
}

func putU64(dst []byte, value uint64) []byte {
	var b [8]byte
	binary.BigEndian.PutUint64(b[:], value)
	return append(dst, b[:]...)
}

func sendChallenge(p, x uint64, seed uint32) {
	payload := []byte{stageTag}
	payload = putU64(payload, p)
	payload = putU64(payload, x)
	payload = append(payload, polynomialDegree)
	var seedBytes [4]byte
	binary.BigEndian.PutUint32(seedBytes[:], seed)
	payload = append(payload, seedBytes[:]...)
	length := len(payload)
	magic := wireMagic()
	raw := append([]byte{}, magic[:]...)
	raw = append(raw, packetChallenge, byte(length>>8), byte(length))
	raw = append(raw, payload...)
	check := packetChallenge ^ byte(length>>8) ^ byte(length)
	for _, b := range payload {
		check ^= b
	}
	raw = append(raw, check)
	if _, err := fmt.Fprintf(os.Stdout, "Secret: %s\n", hex.EncodeToString(raw)); err != nil {
		fail("The session faded away.")
	}
}

func receiveAnswer() uint64 {
	fmt.Fprintln(os.Stdout, "What is your answer?")
	line, err := input.ReadString('\n')
	if err != nil {
		fail("The connection ended before your answer arrived.")
	}
	line = strings.TrimSpace(line)
	if len(line) != 16 {
		fail("Send one 16-digit hex value.")
	}
	raw, err := hex.DecodeString(line)
	if err != nil || len(raw) != 8 {
		fail("That answer was not valid hex.")
	}
	return binary.BigEndian.Uint64(raw)
}

func main() {
	p := randomPrime63()
	x := randomBelow(p)
	seed := randomSeed()

	fmt.Fprintln(os.Stdout, "it is late to turn back")
	fmt.Fprintln(os.Stdout, "someone has been waiting for you for a long time")
	fmt.Fprintln(os.Stdout, "People come and go")
	fmt.Fprintln(os.Stdout, "")
	fmt.Fprintln(os.Stdout, "you are here now")
	fmt.Fprintf(os.Stdout, "p: %d\n", p)
	fmt.Fprintf(os.Stdout, "x: %d\n", x)
	fmt.Fprintf(os.Stdout, "seed: %08x\n", seed)
	sendChallenge(p, x, seed)

	if receiveAnswer() != evaluate(x, p, seed) {
		fail("Wrong answer. The last equation is gone.")
	}

	flag := os.Getenv("FLAG")
	if flag == "" {
		flag = "LappungCTF{local_fake_flag}"
	}
	fmt.Fprintf(os.Stdout, "FLAG: %s\n", flag)
}
