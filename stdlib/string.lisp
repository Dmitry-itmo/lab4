(defun print (str) (
    (loop for i from 0 to ...
        do
            (let ch (load-byte str i))
            (if (= ch 0)
                (write-char ch)
            )
    )
))