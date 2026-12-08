(defun print (str)
    (setq count 0)
    (setq ch 1)

    (while (!= ch 0)
        (setq ch (load-byte str count))

        (if (!= ch 0)
            (write-char ch)
            (+ 0 0)
        )

        (setq count (+ count 1))
    )
)
