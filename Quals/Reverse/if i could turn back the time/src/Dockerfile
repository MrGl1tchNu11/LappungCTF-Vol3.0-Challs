FROM alpine:3.20

COPY ./the_truth /app/chall
COPY ./entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh /app/chall

ENTRYPOINT [ "/entrypoint.sh" ]
CMD ["/app/chall"]