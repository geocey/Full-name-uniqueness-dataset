# Methodology

For a full name \(n\) observed in country corpus \(c\):

\[
P(n\mid c)=\frac{f(n,c)}{N_c}
\]

where:

- \(f(n,c)\) is the observed frequency of the full name;
- \(N_c\) is the number of valid full-name records in the country corpus.

The self-information is:

\[
I(n\mid c)=-\log_2P(n\mid c)
\]

The resulting value is an empirical corpus-based estimate. It is not an exact population probability.
