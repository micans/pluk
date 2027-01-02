// Naming a selection of columns: [P/]SELECT/S, shared by --affix (the input columns) and
// --join^KEY/.. (the columns of the table). plan/JOIN.design.txt section 3.
//
// Each selected column is named P + name + S; P and S may be empty, and an empty SELECT
// means all columns. One '/' is always SELECT/S, two are P/SELECT/S. Capture group 1 of
// a '+' regex replaces the name if the regex has one, as in a renaming compute
// (plan/step26.txt decision 3). A literal '/' is written %2F.
//
// Computes have their own parser (compute::parse_name): there '//' keeps the originals.

use crate::colspec::{self, ColSpec, Element};
use crate::names::ColumnNames;
use crate::opt::pct_decode;

#[derive(Debug, Clone)]
pub struct Naming {
    pub spec:   ColSpec,            // for an empty SELECT: +.*
    pub all:    bool,               // SELECT was empty
    pub prefix: Vec<u8>,            // %-decoded
    pub suffix: Vec<u8>,            // %-decoded
    pub rename: bool,               // a '/' was given, not SELECT alone
}

impl Naming {
    pub fn parse(raw: &[u8]) -> Result<Naming, String> {
        let parts: Vec<&[u8]> = raw.split(|&b| b == b'/').collect();
        let (prefix, spec, suffix) = match parts.as_slice() {
            [spec] => (&b""[..], *spec, &b""[..]),
            [spec, suffix] => (&b""[..], *spec, *suffix),
            [prefix, spec, suffix] => (*prefix, *spec, *suffix),
            _ => return Err("too many '/': expected SPEC/S or P/SPEC/S, for all columns /S, P// or P//S \
                             (a literal / is written %2F)".to_string()),
        };
        let all = spec.is_empty();
        if all && prefix.is_empty() && suffix.is_empty() {
            return Err("no columns, prefix or suffix given (SPEC/S or P/SPEC/S, for all columns /S, P// or P//S)".to_string());
        }
        // As for renaming computes (plan/step26.txt decision 6).
        if parts.len() == 2 && (suffix.contains(&b':') || suffix.starts_with(b"+")) {
            crate::note::note!("pluk: the suffix [{}] of {} looks like a column specification; did you want {}/?",
                               String::from_utf8_lossy(suffix), String::from_utf8_lossy(raw), String::from_utf8_lossy(raw));
        }
        Ok(Naming { spec: colspec::parse(if all { b"+.*" } else { spec }, false)?, all,
                    prefix: pct_decode(prefix), suffix: pct_decode(suffix), rename: parts.len() > 1 })
    }

    // True if no name can change: no prefix, no suffix and no capture group.
    pub fn is_idle(&self) -> bool {
        self.prefix.is_empty() && self.suffix.is_empty()
            && !self.spec.elements.iter().any(|e| matches!(e, Element::Regex { re, .. } if re.captures_len() > 1))
    }

    // The selected columns, in the order of SELECT and each once, with their new names.
    pub fn apply(&self, names: &ColumnNames, label: &str, option: &str) -> Result<Vec<(usize, Vec<u8>)>, String> {
        // Capture groups name columns only when renaming, as in computes.
        let selected = if self.rename {
            self.spec.expand_bases(names, label, option)?
        } else {
            self.spec.expand(names, label, option)?.into_iter().map(|c| (c, None)).collect()
        };
        let mut seen = vec![false; names.len()];
        let mut result = Vec::new();
        for (c, base) in selected {
            if std::mem::replace(&mut seen[c], true) {
                continue;
            }
            let base = base.unwrap_or_else(|| names.name(c).to_vec());
            result.push((c, [&self.prefix[..], &base, &self.suffix].concat()));
        }
        Ok(result)
    }
}


#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn forms() {
        let names = ColumnNames::from_names(["a", "b", "x_c"].iter().map(|n| n.as_bytes().to_vec()).collect());
        let show = |raw: &str| {
            let new = Naming::parse(raw.as_bytes())?.apply(&names, "Test", "test")?;
            Ok::<_, String>(new.iter().map(|(c, n)| format!("{}{}", c, String::from_utf8_lossy(n))).collect::<Vec<_>>().join(" "))
        };
        assert_eq!(show("b:a").unwrap(), "1b 0a");
        assert_eq!(show("/_s").unwrap(), "0a_s 1b_s 2x_c_s");
        assert_eq!(show("p_//").unwrap(), "0p_a 1p_b 2p_x_c");
        assert_eq!(show("p_//_s").unwrap(), "0p_a_s 1p_b_s 2p_x_c_s");
        assert_eq!(show("b:b/_s").unwrap(), "1b_s");
        assert_eq!(show("p_/b/").unwrap(), "1p_b");
        assert_eq!(show("p%2F/b/%3A").unwrap(), "1p/b:");
        assert_eq!(show("+x_(.*)/").unwrap(), "2c");
        assert_eq!(show("/+x_(.*)/").unwrap(), "2c");
        assert_eq!(show("+x_(.*)").unwrap(), "2x_c");
        for bad in ["", "/", "//", "///", "p//a//s", "//a//_s", "zz/_s", "+(/_s"] {
            assert!(show(bad).is_err(), "{}", bad);
        }
        for (raw, idle) in [("a", true), ("a/", true), ("/a/", true), ("+x.*/", true), ("+x(.*)/", false), ("a/_s", false)] {
            assert_eq!(Naming::parse(raw.as_bytes()).unwrap().is_idle(), idle, "{}", raw);
        }
    }
}
