//! Read-only research adapter for cargo-scan v0.3.0. Not an upstream modification.
//! A returned scan is not a completeness certificate: retain and inspect stderr.
use anyhow::{Context, Result};
use cargo_scan::{
    audit_file::AuditFile,
    effect::{SrcLoc, DEFAULT_EFFECT_TYPES},
};
use petgraph::visit::EdgeRef;
use quote::ToTokens;
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{collections::BTreeMap, fs, path::Path};
use syn::spanned::Spanned;

fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}
fn location(loc: &SrcLoc, root: &Path) -> Value {
    let path = loc.dir().join(loc.file());
    json!({"file": path.strip_prefix(root).unwrap_or(&path),
        "start_line":loc.start_line(), "start_col":loc.start_col(),
        "end_line":loc.end_line(), "end_col":loc.end_col()})
}
fn key(sig: &syn::Signature) -> String {
    format!("{}:{}", sig.span().start().line, sig.span().start().column)
}
// Store full item tokens, not merely signature tokens. Parent context is
// independently protected by a whole-file hash; unrecognized declarations
// remain unmapped and require conservative handling by the downstream planner.
fn bodies(items: &[syn::Item], found: &mut BTreeMap<String, Value>) {
    for item in items {
        match item {
            syn::Item::Fn(f) => {
                found.insert(key(&f.sig),json!({"tokens_sha256":digest(f.to_token_stream().to_string().as_bytes()),"kind":"free"}));
            }
            syn::Item::Impl(i) => {
                for member in &i.items {
                    if let syn::ImplItem::Fn(f) = member {
                        found.insert(key(&f.sig),json!({"tokens_sha256":digest(f.to_token_stream().to_string().as_bytes()),"kind":"impl"}));
                    }
                }
            }
            syn::Item::Trait(t) => {
                for member in &t.items {
                    if let syn::TraitItem::Fn(f) = member {
                        found.insert(key(&f.sig),json!({"tokens_sha256":digest(f.to_token_stream().to_string().as_bytes()),"kind":"trait"}));
                    }
                }
            }
            syn::Item::Mod(m) => {
                if let Some((_, nested)) = &m.content {
                    bodies(nested, found);
                }
            }
            _ => (),
        }
    }
}
// A context fingerprint retains signatures, attributes, module/impl/trait
// structure, imports, constants and globals, while replacing function bodies.
// This deliberately widens review for interface and enclosing-context changes.
fn strip_bodies(items: &mut [syn::Item]) {
    for item in items {
        match item {
            syn::Item::Fn(f) => f.block = Box::new(syn::parse_quote!({})),
            syn::Item::Impl(i) => {
                for member in &mut i.items {
                    if let syn::ImplItem::Fn(f) = member {
                        f.block = syn::parse_quote!({});
                    }
                }
            }
            syn::Item::Trait(t) => {
                for member in &mut t.items {
                    if let syn::TraitItem::Fn(f) = member {
                        if f.default.is_some() {
                            f.default = Some(syn::parse_quote!({}));
                        }
                    }
                }
            }
            syn::Item::Mod(m) => {
                if let Some((_, nested)) = &mut m.content {
                    strip_bodies(nested);
                }
            }
            _ => (),
        }
    }
}
fn main() -> Result<()> {
    cargo_scan::util::init_logging();
    let root = fs::canonicalize(std::env::args().nth(1).context("crate path required")?)?;
    let mut files = BTreeMap::new();
    let mut function_tokens = BTreeMap::new();
    let src = root.join("src");
    let walk_root = if src.is_dir() { &src } else { &root };
    for entry in walkdir::WalkDir::new(walk_root).sort_by_file_name() {
        let entry = entry?;
        if !entry.file_type().is_file()
            || entry.path().extension().and_then(|s| s.to_str()) != Some("rs")
        {
            continue;
        }
        let relative = entry
            .path()
            .strip_prefix(&root)?
            .to_string_lossy()
            .to_string();
        let bytes = fs::read(entry.path())?;
        let source = std::str::from_utf8(&bytes)?;
        let ast = syn::parse_file(source).with_context(|| format!("parse failed: {relative}"))?;
        let mut mapped = BTreeMap::new();
        bodies(&ast.items, &mut mapped);
        let mut context = ast.clone();
        strip_bodies(&mut context.items);
        files.insert(
            relative.clone(),
            json!({"sha256":digest(&bytes),"bytes":bytes.len(),"parsed":true,
            "context_tokens_sha256":digest(context.to_token_stream().to_string().as_bytes())}),
        );
        function_tokens.insert(relative, mapped);
    }
    let (audit, scan) = AuditFile::new_caller_checked_default_with_results(
        &root,
        DEFAULT_EFFECT_TYPES,
        false,
        false,
    )?;
    let mut functions = BTreeMap::new();
    for (name, loc) in &scan.fn_locs {
        let l = location(loc, &root);
        let file = l["file"].as_str().context("non-string file")?;
        let body = function_tokens
            .get(file)
            .and_then(|m| m.get(&format!("{}:{}", loc.start_line(), loc.start_col())));
        functions.insert(name.to_string(),json!({"signature_location":l,"full_item":body,
            "loc":scan.fn_loc_tracker.get(name).map(|t|t.get_loc()),"public":scan.pub_fns.contains(name)}));
    }
    let edges: Vec<_> = scan.call_graph.edge_references().map(|e|json!({
        "caller":scan.call_graph[e.source()].to_string(),"callee":scan.call_graph[e.target()].to_string(),"location":location(e.weight(),&root)})).collect();
    let effects: Vec<_> = scan
        .effects
        .iter()
        .map(|e| {
            json!({"caller":e.caller_path(),"callee":e.callee_path(),
        "effect":e.eff_type(),"location":location(e.call_loc(),&root)})
        })
        .collect();
    let mut public_effects = BTreeMap::new();
    for (name, effects) in &audit.pub_caller_checked {
        public_effects.insert(name.to_string(), serde_json::to_value(effects)?);
    }
    let output = json!({"schema":1,"tool_revision":"4331fd0cb3f6dc267f376630e19039e332f6a343",
        "quick_mode":false,"expand_macros":false,"scan_completeness":"requires retained log review; successful return alone insufficient",
        "cargo_manifest_toml":fs::read_to_string(root.join("Cargo.toml"))?,
        "build_script_sha256":if root.join("build.rs").is_file(){Some(digest(&fs::read(root.join("build.rs"))?))}else{None},
        "files":files,"functions":functions,"edges":edges,"effects":effects,"public_effects":public_effects,
        "skipped":{"macros":scan.skipped_macros.get_instances(),"conditional":scan.skipped_conditional_code.get_instances(),
            "calls":scan.skipped_fn_calls.get_instances(),"function_pointers":scan.skipped_fn_ptrs.get_instances(),"other":scan.skipped_other.get_instances()}});
    println!("{}", serde_json::to_string_pretty(&output)?);
    Ok(())
}
