all:
	gcc -o chall chall.c -fstack-protector-strong -D_FORTIFY_SOURCE=2 -Wformat -Wformat-security -pie -fPIE -Wl,-z,relro,-z,now
	zip -r ../dist/not_gacha.zip ./chall ../Dockerfile
clean:
	rm -f chall
	rm -f ../dist/chall
