import React, { useCallback, useEffect, useRef, useState } from "react";
import useItemDraft from "./useItemDraft";
import { createRoot } from "react-dom/client";
import "./style.css";

async function api(path, data, method = "POST") {
  const response = await fetch(
    "/api" + path,
    data === undefined
      ? {}
      : {
          method,
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        },
  );
  const result = await response.json();
  if (!response.ok)
    throw new Error(result.error || "Không hoàn tất được thao tác.");
  return result;
}
const money = (value) =>
  value == null
    ? "Chưa có dữ liệu"
    : new Intl.NumberFormat("vi-VN", {
        style: "currency",
        currency: "VND",
      }).format(value);
const num = (value) =>
  value == null ? "—" : new Intl.NumberFormat("vi-VN").format(value);
const labels = {
  queued: "Chờ xử lý",
  cancelled: "Đã dừng",
  running: "Đang xử lý",
  done: "Hoàn tất",
  failed: "Lỗi",
  verifying: "Cần xác minh",
  scheduled: "Đã lên lịch",
  accepted: "Muse đã nhận",
  published: "Đã đăng",
  unknown: "Chưa rõ",
  in: "Còn hàng",
  out: "Hết hàng",
  draft: "Chờ duyệt",
  sent_manual: "Đã gửi tay",
};
const navigation = [
  ["products", "Sản phẩm", "▦"],
  ["batches", "Lô sản xuất", "▤"],
  ["review", "Duyệt & đăng", "▷"],
  ["comments", "Bình luận", "☷"],
  ["reports", "Báo cáo", "▥"],
  ["settings", "Cài đặt", "⚙"],
];
const kinds = {
  text: "Kịch bản",
  image: "Tạo ảnh",
  speech: "Giọng đọc",
  publish: "Đăng qua Muse",
};
const blankScene = () => ({
  id: crypto.randomUUID(),
  text: "",
  narration: "",
  image_prompt: "",
  duration: 4,
  image: "",
  audio: "",
  spoken_text: "",
});
const sampleCSV =
  "shop_id,product_id,name,url,price,sales,rating,commission,stock,category,features\n12345,67890,Đèn ngủ cảm ứng,https://shopee.vn/product/12345/67890,129000,2450,4.8,8,còn hàng,Nhà cửa,\n12345,67890,Đèn ngủ cảm ứng,https://shopee.vn/product/12345/67890,129000,2450,4.8,8,còn hàng,Nhà cửa,\n,,Dòng thiếu mã,,89000,,,,chưa rõ,,\n";
function download(text, name, type = "text/csv;charset=utf-8") {
  const url = URL.createObjectURL(new Blob(["\ufeff" + text], { type }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function Badge({ value, children }) {
  return (
    <span className={"badge " + value}>
      {children || labels[value] || value}
    </span>
  );
}
function Empty({ title, children, action }) {
  return (
    <div className="empty">
      <div className="empty-mark">↗</div>
      <h2>{title}</h2>
      <p>{children}</p>
      {action}
    </div>
  );
}
function Modal({ title, children, close, wide }) {
  return (
    <div
      className="overlay"
      onMouseDown={(e) => e.target === e.currentTarget && close()}
    >
      <section
        className={"modal " + (wide ? "wide" : "")}
        role="dialog"
        aria-modal="true"
        aria-label={title}
      >
        <div className="modal-head">
          <h2>{title}</h2>
          <button className="icon" onClick={close} aria-label="Đóng">
            ×
          </button>
        </div>
        {children}
      </section>
    </div>
  );
}
function Field({ label, children, hint }) {
  const id = React.useId();
  let assigned = false;
  const controls = React.Children.map(children, (child) => {
    if (
      !assigned &&
      React.isValidElement(child) &&
      ["input", "textarea", "select"].includes(child.type)
    ) {
      assigned = true;
      return React.cloneElement(child, { id });
    }
    return child;
  });
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {controls}
      {hint && <small>{hint}</small>}
    </div>
  );
}
function Action({ children, run, refresh, className = "", disabled = false }) {
  const [busy, setBusy] = useState(false);
  return (
    <button
      className={className}
      disabled={busy || disabled}
      onClick={async () => {
        setBusy(true);
        try {
          await run();
          if (refresh) await refresh();
        } catch (error) {
          window.dispatchEvent(
            new CustomEvent("notice", {
              detail: { message: error.message, error: true },
            }),
          );
        } finally {
          setBusy(false);
        }
      }}
    >
      {busy ? "Đang xử lý…" : children}
    </button>
  );
}
function App() {
  const [page, setPage] = useState(
    navigation.some(([key]) => key === location.hash.slice(1))
      ? location.hash.slice(1)
      : "products",
  );
  const [state, setState] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState(null);
  const [importing, setImporting] = useState(false);
  const stateRef = useRef(null);
  const etagRef = useRef("");
  const requestSequence = useRef(0);
  const refresh = useCallback(async () => {
    const sequence = ++requestSequence.current;
    try {
      const response = await fetch("/api/state", {
        cache: "no-store",
        headers: etagRef.current ? { "If-None-Match": etagRef.current } : {},
      });
      if (response.status === 304) {
        if (sequence === requestSequence.current) setError("");
        return;
      }
      const result = await response.json();
      if (!response.ok)
        throw new Error(result.error || "Không tải được dữ liệu.");
      if (sequence !== requestSequence.current) return;
      etagRef.current = response.headers.get("ETag") || "";
      stateRef.current = result;
      setState(result);
      setError("");
    } catch (error) {
      if (sequence === requestSequence.current) setError(error.message);
    }
  }, []);
  useEffect(() => {
    let stopped = false;
    let timer;
    let generation = 0;
    async function poll() {
      const run = ++generation;
      if (document.hidden) return;
      await refresh();
      if (stopped || run !== generation) return;
      const busy = stateRef.current?.jobs.some((job) =>
        ["queued", "running"].includes(job.status),
      );
      timer = setTimeout(poll, busy ? 2500 : 12000);
    }
    function resume() {
      clearTimeout(timer);
      poll();
    }
    poll();
    document.addEventListener("visibilitychange", resume);
    return () => {
      stopped = true;
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", resume);
    };
  }, [refresh]);
  useEffect(() => {
    let timer;
    const handler = (event) => {
      setNotice(event.detail);
      clearTimeout(timer);
      timer = setTimeout(() => setNotice(null), 7000);
    };
    window.addEventListener("notice", handler);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("notice", handler);
    };
  }, []);
  useEffect(() => {
    const sync = () =>
      setPage(
        navigation.some(([key]) => key === location.hash.slice(1))
          ? location.hash.slice(1)
          : "products",
      );
    window.addEventListener("hashchange", sync);
    return () => window.removeEventListener("hashchange", sync);
  }, []);
  function go(next) {
    setPage(next);
    location.hash = next;
  }
  const active = navigation.find((n) => n[0] === page) || navigation[0];
  return (
    <div className="shell">
      <aside className="sidebar">
        <a className="brand" href="#products" onClick={() => go("products")}>
          <span className="brand-symbol">a</span>aff
          <span className="brand-light">studio</span>
        </a>
        <div className="workspace">
          <span className="workspace-avatar">S</span>
          <div>
            Shopee Affiliate<small>Không gian làm việc cá nhân</small>
          </div>
        </div>
        <nav>
          {navigation.map(([key, name, icon]) => (
            <button
              key={key}
              className={page === key ? "nav-active" : ""}
              onClick={() => go(key)}
            >
              <span>{icon}</span>
              {name}
              {key === "products" && state && <b>{state.products.length}</b>}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <span className="dot" /> Dữ liệu lưu trên máy
          <div>Aff Studio · Phiên bản 0.1</div>
        </div>
      </aside>
      <main>
        <div className="topbar">
          <span>
            Không gian làm việc <span className="muted">/</span>{" "}
            <strong>{active[1]}</strong>
          </span>
          <span className="profile">V</span>
        </div>
        <div
          className={"content " + (page === "batches" ? "studio-content" : "")}
        >
          {error && <div className="alert">{error}</div>}
          {!state ? (
            <Empty title="Đang mở không gian làm việc…" />
          ) : (
            <>
              {page === "products" && (
                <Products
                  state={state}
                  refresh={refresh}
                  openImport={() => setImporting(true)}
                  go={go}
                />
              )}
              {page === "batches" && (
                <Batches state={state} refresh={refresh} />
              )}
              {page === "review" && <Review state={state} refresh={refresh} />}
              {page === "comments" && (
                <Comments state={state} refresh={refresh} />
              )}
              {page === "reports" && (
                <Reports state={state} refresh={refresh} />
              )}
              {page === "settings" && (
                <Settings state={state} refresh={refresh} />
              )}
            </>
          )}
        </div>
      </main>
      {importing && (
        <ImportProducts close={() => setImporting(false)} refresh={refresh} />
      )}{" "}
      {notice && (
        <div
          role="status"
          className={"toast " + (notice.error ? "toast-error" : "")}
        >
          {notice.message}
          <button onClick={() => setNotice(null)}>×</button>
        </div>
      )}
    </div>
  );
}
function Products({ state, refresh, openImport, go }) {
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState([]);
  const [filters, setFilters] = useState({
    stock: "",
    commission: "",
    price: "",
    rating: "",
    sales: "",
    category: "",
  });
  const [detail, setDetail] = useState(null);
  const [batch, setBatch] = useState(false);
  const [config, setConfig] = useState({
    name: "",
    channel: "TikTok",
    variants: 1,
    request_id: crypto.randomUUID(),
  });
  const products = state.products
    .filter(
      (p) =>
        `${p.name} ${p.shop_id} ${p.product_id}`
          .toLowerCase()
          .includes(search.toLowerCase()) &&
        (!filters.stock || (p.stock || "unknown") === filters.stock) &&
        (!filters.commission ||
          (filters.commission === "unknown"
            ? p.commission == null
            : p.commission != null &&
              p.commission >= Number(filters.commission))) &&
        (!filters.price ||
          (p.price != null && p.price <= Number(filters.price))) &&
        (!filters.rating ||
          (p.rating != null && p.rating >= Number(filters.rating))) &&
        (!filters.sales ||
          (p.sales != null && p.sales >= Number(filters.sales))) &&
        (!filters.category || p.category === filters.category),
    )
    .sort((a, b) => b.score - a.score);
  function toggle(id) {
    setSelected((old) =>
      old.includes(id) ? old.filter((x) => x !== id) : [...old, id],
    );
  }
  function filter(key, value) {
    setFilters((f) => ({ ...f, [key]: value }));
  }
  return (
    <>
      <header className="page-head">
        <div>
          <p className="eyebrow">KHO SẢN PHẨM</p>
          <h1>Tìm sản phẩm, bắt đầu nội dung.</h1>
          <p className="subheading">
            Chọn mặt hàng phù hợp để đưa vào lô sản xuất của bạn.
          </p>
        </div>
        <button className="primary" onClick={openImport}>
          ＋ Nhập sản phẩm
        </button>
      </header>
      <section className="metrics">
        <div>
          <span>Tổng sản phẩm</span>
          <strong>{num(state.products.length)}</strong>
        </div>
        <div>
          <span>Đã xác nhận còn hàng</span>
          <strong>
            {state.products.filter((p) => p.stock === "in").length}
          </strong>
        </div>
        <div>
          <span>Có dữ liệu hoa hồng</span>
          <strong>
            {state.products.filter((p) => p.commission != null).length}
          </strong>
        </div>
        <div>
          <span>Video trong sản xuất</span>
          <strong>{state.items.length}</strong>
        </div>
      </section>
      <section className="panel">
        <div className="panel-tools">
          <div className="search">
            <span>⌕</span>
            <input
              aria-label="Tìm sản phẩm"
              placeholder="Tìm tên, mã sản phẩm, mã shop…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select
            aria-label="Tồn kho"
            value={filters.stock}
            onChange={(e) => filter("stock", e.target.value)}
          >
            <option value="">Tất cả tồn kho</option>
            <option value="in">Còn hàng</option>
            <option value="out">Hết hàng</option>
            <option value="unknown">Chưa rõ</option>
          </select>
          <select
            aria-label="Hoa hồng"
            value={filters.commission}
            onChange={(e) => filter("commission", e.target.value)}
          >
            <option value="">Hoa hồng</option>
            <option value="0">Có dữ liệu (từ 0%)</option>
            <option value="5">Từ 5%</option>
            <option value="10">Từ 10%</option>
            <option value="unknown">Chưa có dữ liệu</option>
          </select>
          <input
            className="filter-number"
            type="number"
            min="0"
            placeholder="Giá tối đa"
            aria-label="Giá tối đa"
            value={filters.price}
            onChange={(e) => filter("price", e.target.value)}
          />
        </div>
        <div className="secondary-tools">
          <select
            aria-label="Ngành hàng"
            value={filters.category}
            onChange={(e) => filter("category", e.target.value)}
          >
            <option value="">Mọi ngành hàng</option>
            {[
              ...new Set(state.products.map((p) => p.category).filter(Boolean)),
            ].map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
          <select
            aria-label="Đánh giá"
            value={filters.rating}
            onChange={(e) => filter("rating", e.target.value)}
          >
            <option value="">Mọi đánh giá</option>
            <option value="4">Từ 4 sao</option>
            <option value="4.5">Từ 4,5 sao</option>
          </select>
          <input
            type="number"
            min="0"
            placeholder="Lượt bán tối thiểu"
            value={filters.sales}
            onChange={(e) => filter("sales", e.target.value)}
          />
          <span>{products.length} sản phẩm · Xếp theo điểm phù hợp</span>
        </div>
        {selected.length > 0 && (
          <div className="selection">
            <span>
              Đã chọn <strong>{selected.length}</strong> sản phẩm
            </span>
            <button className="small" onClick={() => setSelected([])}>
              Bỏ chọn
            </button>
            <button
              className="primary small"
              onClick={() => {
                setConfig((c) => ({ ...c, request_id: crypto.randomUUID() }));
                setBatch(true);
              }}
            >
              Tạo lô nội dung →
            </button>
          </div>
        )}
        {!state.products.length ? (
          <Empty
            title="Kho sản phẩm đang chờ bạn"
            action={
              <button onClick={openImport}>Nhập file CSV đầu tiên</button>
            }
          >
            Nhập danh sách Shopee để xem giá, đánh giá và hoa hồng trong cùng
            một nơi.
          </Empty>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>
                    <input
                      aria-label="Chọn tất cả kết quả còn hàng"
                      type="checkbox"
                      checked={
                        products.some((p) => p.stock !== "out") &&
                        products
                          .filter((p) => p.stock !== "out")
                          .every((p) => selected.includes(p.id))
                      }
                      onChange={(e) =>
                        setSelected(
                          e.target.checked
                            ? products
                                .filter((p) => p.stock !== "out")
                                .map((p) => p.id)
                            : [],
                        )
                      }
                    />
                  </th>
                  <th>Sản phẩm</th>
                  <th>Giá</th>
                  <th>Lượt bán</th>
                  <th>Đánh giá</th>
                  <th>Hoa hồng</th>
                  <th>Tồn kho</th>
                </tr>
              </thead>
              <tbody>
                {products.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <input
                        type="checkbox"
                        aria-label={"Chọn " + p.name}
                        disabled={p.stock === "out"}
                        checked={selected.includes(p.id)}
                        onChange={() => toggle(p.id)}
                      />
                    </td>
                    <td>
                      <button
                        className="product-cell"
                        onClick={() => setDetail(p)}
                      >
                        {p.image ? (
                          <img
                            src={p.image}
                            alt=""
                            onError={(e) => {
                              e.target.style.visibility = "hidden";
                            }}
                          />
                        ) : (
                          <span className="image-placeholder">Ảnh</span>
                        )}
                        <span>
                          <strong>{p.name}</strong>
                          <small>SP {p.product_id}</small>
                          <em>{p.reasons.join(" · ")}</em>
                        </span>
                      </button>
                    </td>
                    <td className="numeric">{money(p.price)}</td>
                    <td>
                      {num(p.sales)}
                      {p.sales_delta != null && (
                        <small
                          title={
                            "So với " +
                            new Date(p.delta_since).toLocaleString("vi-VN")
                          }
                        >
                          {p.sales_delta >= 0 ? "+" : ""}
                          {num(p.sales_delta)} từ lần cập nhật trước
                        </small>
                      )}
                    </td>
                    <td>{p.rating == null ? "—" : "★ " + p.rating}</td>
                    <td>
                      {p.commission == null ? (
                        <span className="muted">Chưa có</span>
                      ) : (
                        <span className="commission">{p.commission}%</span>
                      )}
                    </td>
                    <td>
                      <Badge value={p.stock || "unknown"} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {!products.length && (
              <p className="empty-inline">Không có sản phẩm khớp bộ lọc.</p>
            )}
          </div>
        )}
      </section>
      <p className="footnote">
        Điểm phù hợp dựa trên dữ liệu được nhập. Mở sản phẩm để xem nguồn và lần
        cập nhật.
      </p>
      {detail && (
        <Modal title={detail.name} close={() => setDetail(null)}>
          <div className="product-detail">
            {detail.image && (
              <img
                className="detail-image"
                src={detail.image}
                alt={detail.name}
              />
            )}
            <dl>
              {[
                ["Mã sản phẩm", detail.product_id],
                ["Mã shop", detail.shop_id],
                ["Giá", money(detail.price)],
                ["Lượt bán", num(detail.sales)],
                ["Đánh giá", detail.rating ?? "Chưa có"],
                [
                  "Hoa hồng",
                  detail.commission == null
                    ? "Chưa có"
                    : detail.commission + "%",
                ],
                ["Nguồn", detail.source],
                ["Cập nhật", new Date(detail.updated).toLocaleString("vi-VN")],
              ].map(([k, v]) => (
                <React.Fragment key={k}>
                  <dt>{k}</dt>
                  <dd>{v}</dd>
                </React.Fragment>
              ))}
            </dl>
            <p>{detail.features || "Chưa bổ sung tính năng đã xác minh."}</p>
            <a
              className="button"
              href={detail.url}
              target="_blank"
              rel="noreferrer"
            >
              Mở trên Shopee ↗
            </a>
            <button onClick={() => navigator.clipboard.writeText(detail.url)}>
              Sao chép URL
            </button>
            <p className="muted">
              {state.items.filter((i) => i.product.id === detail.id).length}{" "}
              video đã tạo cho sản phẩm này
            </p>
          </div>
        </Modal>
      )}
      {batch && (
        <Modal title="Tạo lô nội dung" close={() => setBatch(false)}>
          <p>
            {selected.length} sản phẩm được chọn. Mỗi video sẽ theo dõi độc lập.
          </p>
          <Field label="Tên lô">
            <input
              value={config.name}
              onChange={(e) => setConfig({ ...config, name: e.target.value })}
              placeholder="Ví dụ: Đồ gia dụng chọn lọc"
            />
          </Field>
          <div className="form-grid">
            <Field label="Kênh">
              <select
                value={config.channel}
                onChange={(e) =>
                  setConfig({ ...config, channel: e.target.value })
                }
              >
                <option>TikTok</option>
                <option>Facebook</option>
              </select>
            </Field>
            <Field label="Biến thể / sản phẩm">
              <input
                type="number"
                min="1"
                max="10"
                value={config.variants}
                onChange={(e) =>
                  setConfig({ ...config, variants: e.target.value })
                }
              />
            </Field>
          </div>
          <div className="callout">
            {selected.length * Number(config.variants)} video · Mẫu giới thiệu 3
            cảnh · Link chuẩn bị song song với tư liệu
          </div>
          <Action
            className="primary full"
            run={async () => {
              await api("/batches", { ...config, product_ids: selected });
              await refresh();
              setBatch(false);
              go("batches");
            }}
          >
            Xác nhận tạo lô
          </Action>
        </Modal>
      )}
    </>
  );
}
function ImportProducts({ close, refresh }) {
  const [text, setText] = useState("");
  const [parsed, setParsed] = useState(null);
  const [mapping, setMapping] = useState(null);
  const [result, setResult] = useState(null);
  const valid = parsed?.rows.filter((r) => !r.error) || [];
  return (
    <Modal wide title="Nhập sản phẩm từ CSV" close={close}>
      <div className="row between">
        <p>Ghép cột, kiểm tra rồi nhập những dòng hợp lệ.</p>
        <button onClick={() => download(sampleCSV, "san-pham-mau.csv")}>
          Tải mẫu CSV
        </button>
      </div>
      <Field label="Chọn tệp CSV UTF-8">
        <input
          type="file"
          accept=".csv,text/csv"
          onChange={async (e) => {
            if (!e.target.files[0]) return;
            setText(await e.target.files[0].text());
            setParsed(null);
            setMapping(null);
            setResult(null);
          }}
        />
      </Field>
      <Field label="Nội dung CSV">
        <textarea
          rows="5"
          placeholder="Dán nội dung CSV hoặc tải tệp ở trên…"
          value={text}
          onChange={(e) => {
            setText(e.target.value);
            setParsed(null);
            setMapping(null);
          }}
        />
      </Field>
      <Action
        run={async () => {
          const result = await api("/products/preview", { csv: text });
          setParsed(result);
          setMapping(result.mapping);
          setResult(null);
        }}
        disabled={!text}
      >
        Đọc và xem trước
      </Action>
      {parsed && (
        <>
          <div className="mapping">
            {Object.entries(parsed.fields).map(([key, label]) => (
              <Field key={key} label={label}>
                <select
                  value={mapping[key] || ""}
                  onChange={(e) =>
                    setMapping({ ...mapping, [key]: e.target.value })
                  }
                >
                  <option value="">Bỏ qua</option>
                  {parsed.headers.map((h) => (
                    <option key={h}>{h}</option>
                  ))}
                </select>
              </Field>
            ))}
          </div>
          <Action
            run={async () => {
              setParsed(await api("/products/preview", { csv: text, mapping }));
            }}
          >
            Kiểm tra lại cột đã ghép
          </Action>
          <div className="callout">
            {valid.length} dòng hợp lệ ·{" "}
            {parsed.rows.filter((r) => r.error).length} dòng lỗi ·{" "}
            {parsed.rows.filter((r) => r.duplicate).length} dòng lặp trong file
          </div>
          <div className="table-wrap import-table">
            <table>
              <thead>
                <tr>
                  <th>Dòng</th>
                  <th>Sản phẩm</th>
                  <th>Kết quả kiểm tra</th>
                </tr>
              </thead>
              <tbody>
                {parsed.rows.map((r) => (
                  <tr key={r.line}>
                    <td>{r.line}</td>
                    <td>
                      {r.product?.name || Object.values(r.raw).join(" · ")}
                    </td>
                    <td>
                      {r.error ? (
                        <span className="error-text">{r.error}</span>
                      ) : r.duplicate ? (
                        "Gộp vào sản phẩm đã có"
                      ) : (
                        "Hợp lệ"
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="row between">
            <button
              onClick={() => {
                const errors = parsed.rows.filter((r) => r.error);
                download(
                  "line,error\n" +
                    errors
                      .map((r) => `${r.line},${JSON.stringify(r.error)}`)
                      .join("\n"),
                  "loi-nhap.csv",
                );
              }}
            >
              Tải danh sách lỗi
            </button>
            <Action
              className="primary"
              disabled={
                !valid.length ||
                !!result ||
                JSON.stringify(mapping) !== JSON.stringify(parsed.mapping)
              }
              run={async () => {
                const r = await api("/products/import", { csv: text, mapping });
                setResult(r);
                await refresh();
              }}
            >
              Nhập các dòng hợp lệ
            </Action>
          </div>
          {result && (
            <p className="success">
              Đã nhập {result.created} sản phẩm mới, {result.updated} lượt cập
              nhật. Có thể đóng cửa sổ.
            </p>
          )}
        </>
      )}
    </Modal>
  );
}
function BulkResult({ result, items, close }) {
  if (!result) return null;
  const successCount = result.queued?.length ?? result.approved?.length ?? 0;
  return (
    <section className="callout bulk-result" role="status">
      <div className="row between">
        <strong>
          {successCount} mục {result.queued ? "đã vào hàng dựng" : "đã duyệt"} ·{" "}
          {result.skipped.length} mục bỏ qua
        </strong>
        <button className="small" onClick={close}>
          Đóng kết quả
        </button>
      </div>
      {result.skipped.map((entry) => {
        const item = items.find((i) => i.id === entry.item_id);
        return (
          <p key={entry.item_id}>
            {item
              ? item.product.name + " · Biến thể " + item.variant
              : entry.item_id}{" "}
            — {entry.reason}
          </p>
        );
      })}
    </section>
  );
}

function Batches({ state, refresh }) {
  const [batchId, setBatchId] = useState("");
  const [itemId, setItemId] = useState("");
  const [onlyErrors, setOnlyErrors] = useState(false);
  const [bulkPrompts, setBulkPrompts] = useState(null);
  const [bulkResult, setBulkResult] = useState(null);
  const currentBatch = batchId || state.batches[0]?.id;
  const items = state.items.filter((i) => i.batch_id === currentBatch);
  const selected = items.find((i) => i.id === itemId) || items[0];
  if (!state.batches.length)
    return (
      <>
        <header className="page-head">
          <div>
            <p className="eyebrow">LÔ SẢN XUẤT</p>
            <h1>Từ sản phẩm đến video.</h1>
          </div>
        </header>
        <Empty title="Chưa có lô sản xuất">
          Chọn sản phẩm trong kho rồi bấm Tạo lô nội dung.
        </Empty>
      </>
    );
  return (
    <>
      <header className="page-head compact">
        <div>
          <p className="eyebrow">LÔ SẢN XUẤT</p>
          <h1>Xưởng nội dung</h1>
        </div>
        <div className="row">
          <select
            aria-label="Chọn lô"
            value={currentBatch}
            onChange={(e) => {
              setBatchId(e.target.value);
              setItemId("");
            }}
          >
            {state.batches.map((b) => (
              <option key={b.id} value={b.id}>
                {b.name} · {b.channel}
              </option>
            ))}
          </select>
          <button onClick={() => setBulkPrompts({ ...state.prompts })}>
            Prompt cả lô
          </button>
          <Action
            run={async () => {
              setBulkResult(
                await api("/batches/" + currentBatch + "/render", {
                  versions: Object.fromEntries(
                    items.map((item) => [item.id, item.version]),
                  ),
                }),
              );
            }}
            refresh={refresh}
          >
            Dựng mục đủ tư liệu
          </Action>
          <a className="button" href={"/api/links.csv?batch=" + currentBatch}>
            Xuất CSV link
          </a>
        </div>
      </header>
      {bulkPrompts && (
        <Modal
          title="Áp dụng prompt cho cả lô"
          close={() => setBulkPrompts(null)}
        >
          <p>
            Áp dụng cho {items.length} video trong lô. Prompt mới được dùng ở
            lần gọi AI tiếp theo.
          </p>
          {["text", "image", "speech"].map((kind) => (
            <Field key={kind} label={kinds[kind]}>
              <textarea
                rows="4"
                value={bulkPrompts[kind]}
                onChange={(e) =>
                  setBulkPrompts({ ...bulkPrompts, [kind]: e.target.value })
                }
              />
            </Field>
          ))}
          <Action
            className="primary full"
            run={async () => {
              await api("/batches/" + currentBatch + "/prompts", {
                prompts: bulkPrompts,
                versions: Object.fromEntries(
                  items.map((i) => [i.id, i.version]),
                ),
              });
              setBulkPrompts(null);
            }}
            refresh={refresh}
          >
            Xác nhận áp dụng
          </Action>
        </Modal>
      )}
      <BulkResult
        result={bulkResult}
        items={items}
        close={() => setBulkResult(null)}
      />
      <div className="studio">
        <aside className="item-list">
          <div className="item-list-head">
            <strong>{items.length} video</strong>
            <label>
              <input
                type="checkbox"
                checked={onlyErrors}
                onChange={(e) => setOnlyErrors(e.target.checked)}
              />{" "}
              Mục lỗi
            </label>
          </div>
          {items
            .filter(
              (i) =>
                !onlyErrors ||
                state.jobs.some(
                  (j) => j.item_id === i.id && j.status === "failed",
                ),
            )
            .map((i) => (
              <button
                key={i.id}
                className={
                  "item-card " + (selected?.id === i.id ? "active" : "")
                }
                onClick={() => setItemId(i.id)}
              >
                <span className="item-top">{i.product.name}</span>
                <small>
                  Biến thể {i.variant} · {i.channel}
                </small>
                <div className="mini-status">
                  <span className={i.link_checked ? "ready" : ""}>Link</span>
                  <span className={i.scenes.length ? "ready" : ""}>
                    Tư liệu
                  </span>
                  <span className={i.video ? "ready" : ""}>Video</span>
                </div>
              </button>
            ))}
        </aside>
        {selected && (
          <Editor
            key={selected.id}
            item={selected}
            state={state}
            refresh={refresh}
          />
        )}
      </div>
    </>
  );
}
function Editor({ item, state, refresh }) {
  const { draft, dirty, edit, discard, acceptSaved, current, storageError } =
    useItemDraft(item);
  const [tab, setTab] = useState("scenes");
  const [connections, setConnections] = useState({});
  function sceneEdit(index, values) {
    edit({
      scenes: draft.scenes.map((s, n) =>
        n === index ? { ...s, ...values } : s,
      ),
    });
  }
  async function save() {
    const submitted = current.current;
    const updated = await api("/items/" + item.id, submitted, "PUT");
    const complete = acceptSaved(updated, submitted);
    return complete ? updated : null;
  }
  async function upload(index, kind, file) {
    const target = current.current.scenes[index];
    const form = new FormData();
    form.append("file", file);
    form.append("kind", kind);
    const response = await fetch("/api/assets", { method: "POST", body: form });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error);
    const latest = current.current;
    const position = latest.scenes.findIndex((scene) => scene.id === target.id);
    if (position < 0)
      throw new Error(
        "Cảnh đã bị xóa trong lúc tải tư liệu. Các thay đổi khác vẫn được giữ.",
      );
    if (
      kind === "audio" &&
      latest.scenes[position].narration !== target.narration
    )
      throw new Error(
        "Lời đọc đã đổi trong lúc tải audio. Chọn lại audio cho lời đọc mới.",
      );
    edit({
      scenes: latest.scenes.map((scene, n) =>
        n === position
          ? {
              ...scene,
              ...(kind === "image"
                ? { image: result.file }
                : { audio: result.file, spoken_text: target.narration }),
            }
          : scene,
      ),
    });
  }
  async function run(kind, scene) {
    const updated = dirty ? await save() : current.current;
    if (!updated)
      throw new Error(
        "Có chỉnh sửa mới trong lúc lưu. Lưu bản mới trước khi chạy tác vụ.",
      );
    const connectionId =
      connections[kind] || state.connections.find((c) => c.kind === kind)?.id;
    await api("/items/" + item.id + "/jobs", {
      kind,
      scene,
      version: updated.version,
      connection_id: connectionId,
    });
    await refresh();
  }
  const itemJobs = state.jobs.filter((job) => job.item_id === item.id);
  const activeJobs = itemJobs.filter((job) =>
    ["queued", "running"].includes(job.status),
  );
  const busy = activeJobs.length > 0;
  const jobs = [
    ...activeJobs,
    ...itemJobs.filter((job) => !["queued", "running"].includes(job.status)),
  ].slice(0, 4);
  const connectionSelect = (kind) => (
    <select
      aria-label={"Kết nối " + kinds[kind]}
      value={
        connections[kind] ||
        state.connections.find((c) => c.kind === kind)?.id ||
        ""
      }
      onChange={(e) =>
        setConnections({ ...connections, [kind]: e.target.value })
      }
    >
      <option value="">Chưa có API {kinds[kind].toLowerCase()}</option>
      {state.connections
        .filter((c) => c.kind === kind)
        .map((c) => (
          <option key={c.id} value={c.id}>
            {c.name} · {c.model}
          </option>
        ))}
    </select>
  );
  return (
    <>
      <section className="editor">
        <div className="editor-head">
          <div>
            <h2>{item.product.name}</h2>
            <small>
              {item.id} · Biến thể {item.variant}
            </small>
          </div>
          <Action
            className="primary small"
            run={save}
            refresh={refresh}
            disabled={!dirty}
          >
            Lưu chỉnh sửa
          </Action>
        </div>
        {storageError && !dirty && <div className="alert">{storageError}</div>}
        {dirty && (
          <div className="draft-status" role="status">
            <span>
              {storageError ||
                "Bản nháp đã lưu trên trình duyệt. Có thể quay lại sau khi chuyển màn hình."}
            </span>
            <button className="small" onClick={discard}>
              Bỏ nháp, nạp bản máy chủ
            </button>
          </div>
        )}
        {dirty && item.version !== draft.version && (
          <div className="alert">
            Máy chủ có phiên bản mới. Bản nháp của bạn vẫn được giữ và chưa ghi
            đè lên bản mới.
            <button
              className="small"
              onClick={() =>
                download(
                  JSON.stringify(draft, null, 2),
                  item.id + "-draft.json",
                  "application/json",
                )
              }
            >
              Tải bản nháp để đối chiếu
            </button>
          </div>
        )}
        <div className="tabs">
          {[
            ["scenes", "Cảnh & nội dung"],
            ["prompts", "Prompt AI"],
            ["link", "Link & SubID"],
          ].map(([key, label]) => (
            <button
              key={key}
              className={tab === key ? "active" : ""}
              onClick={() => setTab(key)}
            >
              {label}
            </button>
          ))}
        </div>
        {tab === "prompts" && (
          <div className="editor-body">
            <p className="muted">
              Sửa cho video này. Mẫu mặc định của các lô mới nằm trong Cài đặt.
            </p>
            {["text", "image", "speech"].map((kind) => (
              <Field key={kind} label={"Prompt " + kinds[kind].toLowerCase()}>
                <textarea
                  rows="5"
                  value={draft.prompts[kind]}
                  onChange={(e) =>
                    edit({
                      prompts: { ...draft.prompts, [kind]: e.target.value },
                    })
                  }
                />
                {connectionSelect(kind)}
              </Field>
            ))}
            <Field label="Giọng đọc">
              <input
                value={draft.voice}
                onChange={(e) => edit({ voice: e.target.value })}
              />
            </Field>
            <p className="footnote">
              Chỉ dẫn giọng cần model hỗ trợ trường instructions. Kết quả được
              lưu theo phiên bản đầu vào.
            </p>
            <div className="row">
              <Action run={() => run("text")} disabled={busy}>
                Tạo kịch bản bằng AI
              </Action>
              <Action
                run={async () => {
                  await api("/settings", { prompts: draft.prompts });
                }}
                refresh={refresh}
              >
                Lưu thành mẫu mặc định
              </Action>
            </div>
          </div>
        )}
        {tab === "link" && (
          <div className="editor-body">
            <div className="callout">
              Tạo link bằng công cụ Shopee Affiliate của bạn rồi nhập lại cùng
              SubID. Đối chiếu định dạng SubID với quyền tài khoản.
            </div>
            <Field label="SubID">
              <input
                value={draft.subid}
                onChange={(e) => edit({ subid: e.target.value })}
                placeholder="Nhập SubID đã dùng khi tạo link"
              />
            </Field>
            <button
              onClick={() =>
                edit({
                  subid:
                    item.id.replace("vid_", "") +
                    (item.channel === "TikTok" ? "tt" : "fb"),
                })
              }
            >
              Gợi ý mã riêng cho biến thể
            </button>
            <Field label="Link affiliate">
              <input
                value={draft.affiliate_url}
                onChange={(e) =>
                  edit({ affiliate_url: e.target.value, link_checked: false })
                }
              />
            </Field>
            <div className="row">
              {draft.affiliate_url && (
                <a
                  className="button"
                  href={
                    /^https?:\/\//.test(draft.affiliate_url)
                      ? draft.affiliate_url
                      : "#"
                  }
                  target="_blank"
                  rel="noreferrer"
                >
                  Mở kiểm tra sản phẩm ↗
                </a>
              )}
              <button
                onClick={() => navigator.clipboard.writeText(draft.subid)}
              >
                Sao chép SubID
              </button>
            </div>
            <label className="check">
              <input
                type="checkbox"
                checked={draft.link_checked}
                disabled={
                  draft.affiliate_url !== item.affiliate_url ||
                  !draft.affiliate_url
                }
                onChange={(e) => edit({ link_checked: e.target.checked })}
              />{" "}
              Tôi đã mở link và xác nhận đúng sản phẩm
            </label>
            <p className="footnote">
              Lưu link trước rồi xác nhận đích. Việc ghi nhận SubID được kiểm
              tra riêng trong báo cáo.
            </p>
            <a href={item.product.url} target="_blank" rel="noreferrer">
              Mở URL sản phẩm gốc ↗
            </a>
          </div>
        )}
        {tab === "scenes" && (
          <div className="editor-body">
            <div className="row between">
              <span className="muted">
                {draft.scenes.length} cảnh · {draft.channel} · 9:16
              </span>
              <button
                className="small"
                onClick={() =>
                  edit({ scenes: [...draft.scenes, blankScene()] })
                }
                disabled={draft.scenes.length >= 12}
              >
                ＋ Thêm cảnh
              </button>
            </div>
            {!draft.scenes.length && (
              <div className="callout">
                Thêm cảnh để soạn tay, hoặc mở Prompt AI để tạo bản nháp qua API
                đã cấu hình.
              </div>
            )}
            {draft.scenes.map((s, index) => (
              <article className="scene" key={s.id}>
                <div className="row between">
                  <strong>Cảnh {index + 1}</strong>
                  <div className="row">
                    <button
                      className="small"
                      disabled={index === 0}
                      onClick={() => {
                        const scenes = [...draft.scenes];
                        [scenes[index - 1], scenes[index]] = [
                          scenes[index],
                          scenes[index - 1],
                        ];
                        edit({ scenes });
                      }}
                    >
                      ↑
                    </button>
                    <button
                      className="small"
                      disabled={index === draft.scenes.length - 1}
                      onClick={() => {
                        const scenes = [...draft.scenes];
                        [scenes[index + 1], scenes[index]] = [
                          scenes[index],
                          scenes[index + 1],
                        ];
                        edit({ scenes });
                      }}
                    >
                      ↓
                    </button>
                    <button
                      className="small"
                      onClick={() =>
                        edit({
                          scenes: draft.scenes.filter((_, n) => n !== index),
                        })
                      }
                    >
                      Xóa
                    </button>
                  </div>
                </div>
                <div className="scene-content">
                  <div className="scene-image">
                    {s.image ? (
                      <img
                        src={"/media/" + s.image}
                        alt={"Ảnh cảnh " + (index + 1)}
                      />
                    ) : (
                      <span>Chọn ảnh cảnh</span>
                    )}
                    <label className="upload-button">
                      Tải ảnh
                      <input
                        type="file"
                        accept="image/*"
                        onChange={async (e) => {
                          if (!e.target.files[0]) return;
                          try {
                            await upload(index, "image", e.target.files[0]);
                          } catch (error) {
                            window.dispatchEvent(
                              new CustomEvent("notice", {
                                detail: { message: error.message, error: true },
                              }),
                            );
                          }
                        }}
                      />
                    </label>
                  </div>
                  <div>
                    <Field label="Chữ trên màn hình / phụ đề">
                      <textarea
                        rows="2"
                        value={s.text}
                        onChange={(e) =>
                          sceneEdit(index, { text: e.target.value })
                        }
                      />
                    </Field>
                    <Field label="Lời đọc">
                      <textarea
                        rows="2"
                        value={s.narration}
                        onChange={(e) =>
                          sceneEdit(index, {
                            narration: e.target.value,
                            audio: "",
                            spoken_text: "",
                          })
                        }
                      />
                    </Field>
                  </div>
                </div>
                <details>
                  <summary>Prompt ảnh và giọng cho cảnh này</summary>
                  <Field label="Mô tả ảnh riêng cho cảnh">
                    <textarea
                      value={s.image_prompt}
                      onChange={(e) =>
                        sceneEdit(index, { image_prompt: e.target.value })
                      }
                    />
                  </Field>
                  {connectionSelect("image")}
                  <Action run={() => run("image", index)} disabled={busy}>
                    Tạo lại ảnh cảnh này
                  </Action>
                  {connectionSelect("speech")}
                  <Action run={() => run("speech", index)} disabled={busy}>
                    Tạo giọng đọc
                  </Action>
                  <Field label="Hoặc tải âm thanh đã có">
                    <input
                      type="file"
                      accept="audio/*"
                      onChange={async (e) => {
                        if (!e.target.files[0]) return;
                        try {
                          await upload(index, "audio", e.target.files[0]);
                        } catch (error) {
                          window.dispatchEvent(
                            new CustomEvent("notice", {
                              detail: { message: error.message, error: true },
                            }),
                          );
                        }
                      }}
                    />
                  </Field>
                </details>
                {s.audio && <audio controls src={"/media/" + s.audio} />}
                <Field label="Thời lượng cảnh tối thiểu (giây)">
                  <input
                    type="number"
                    min="1"
                    max="120"
                    value={s.duration}
                    onChange={(e) =>
                      sceneEdit(index, { duration: e.target.value })
                    }
                  />
                </Field>
              </article>
            ))}
            <Field label="Caption bài đăng">
              <textarea
                rows="4"
                value={draft.caption}
                onChange={(e) => edit({ caption: e.target.value })}
              />
            </Field>
            <label className="check">
              <input
                type="checkbox"
                checked={draft.silent}
                onChange={(e) => edit({ silent: e.target.checked })}
              />{" "}
              Dựng không lời đọc (chỉ hình và phụ đề)
            </label>
          </div>
        )}
      </section>
      <aside className="preview">
        <div className="preview-title">
          Xem trước video <span>9:16</span>
        </div>
        <div className="phone">
          {item.video ? (
            <video key={item.video} src={"/media/" + item.video} controls />
          ) : draft.scenes[0]?.image ? (
            <>
              <img
                src={"/media/" + draft.scenes[0].image}
                alt="Ảnh bìa xem trước"
              />
              <div className="phone-caption">{draft.scenes[0].text}</div>
            </>
          ) : (
            <div className="phone-empty">
              <span>▷</span>
              <p>Video sẽ xuất hiện tại đây</p>
              <small>Thêm ảnh và nội dung để bắt đầu.</small>
            </div>
          )}
        </div>
        <p className="footnote">
          {dirty
            ? "Có chỉnh sửa chưa lưu. Khi dựng, tool sẽ lưu bản này trước."
            : item.video
              ? "Video của bản đã lưu hiện tại."
              : "Ảnh đầu cảnh được dùng làm ảnh bìa."}
        </p>
        <Action
          className="primary full"
          run={() => run("render")}
          disabled={busy}
        >
          ▷ Dựng video bằng FFmpeg
        </Action>
        {item.issues.length > 0 && (
          <div className="requirements">
            {item.issues.map((issue) => (
              <p key={issue}>○ {issue}</p>
            ))}
          </div>
        )}
        {jobs.map((j) => (
          <div className="job" key={j.id}>
            <div>
              <span>{j.kind === "render" ? "Dựng video" : kinds[j.kind]}</span>
              <Badge value={j.status} />
            </div>
            {j.error && <p className="error-text">{j.error}</p>}
            {["failed", "cancelled"].includes(j.status) && (
              <Action
                className="small"
                disabled={busy || dirty}
                run={() =>
                  api("/jobs/" + j.id + "/retry", { version: item.version })
                }
                refresh={refresh}
              >
                Chạy lại với bản đã lưu
              </Action>
            )}

            {j.status === "queued" && (
              <Action
                className="small"
                run={() => api("/jobs/" + j.id + "/cancel", {})}
                refresh={refresh}
              >
                Dừng tác vụ chờ
              </Action>
            )}
          </div>
        ))}
      </aside>
    </>
  );
}
function Review({ state, refresh }) {
  const [selected, setSelected] = useState("");
  const [selectedForApproval, setSelectedForApproval] = useState([]);
  const [bulkResult, setBulkResult] = useState(null);
  const [filter, setFilter] = useState("");
  const [url, setUrl] = useState("");
  const [tag, setTag] = useState("unknown");
  const [publish, setPublish] = useState({
    connection_id: "",
    account: "",
    mode: "now",
    date: "",
    instruction: "",
  });
  const items = state.items.filter(
    (i) =>
      !filter ||
      (filter === "ready"
        ? !i.issues.length && !i.approved_id
        : !!i.approved_id),
  );
  const item = items.find((i) => i.id === selected) || items[0];
  const eligible = items.filter(
    (item) => !item.approved_id && !item.issues.length,
  );
  const selectable = eligible.slice(0, 200);
  return (
    <>
      <header className="page-head">
        <div>
          <p className="eyebrow">DUYỆT & ĐĂNG</p>
          <h1>Mọi thứ sẵn sàng lên bài.</h1>
          <p className="subheading">
            Kiểm tra video, caption và sản phẩm trước khi xuất bản.
          </p>
        </div>
        <select
          aria-label="Lọc bài duyệt"
          value={filter}
          onChange={(e) => {
            setFilter(e.target.value);
            setSelectedForApproval([]);
          }}
        >
          <option value="">Tất cả nội dung</option>
          <option value="ready">Đủ điều kiện duyệt</option>
          <option value="approved">Đã duyệt</option>
        </select>
      </header>
      {(eligible.length > 0 || selectedForApproval.length > 0) && (
        <div className="selection review-selection">
          <label className="check">
            <input
              type="checkbox"
              aria-label="Chọn bài đủ điều kiện duyệt"
              checked={
                selectable.length > 0 &&
                selectable.every((item) =>
                  selectedForApproval.some(
                    (entry) =>
                      entry.id === item.id && entry.version === item.version,
                  ),
                )
              }
              onChange={(event) =>
                setSelectedForApproval(
                  event.target.checked
                    ? selectable.map((item) => ({
                        id: item.id,
                        version: item.version,
                      }))
                    : [],
                )
              }
            />{" "}
            Chọn {selectable.length} bài đủ điều kiện
          </label>
          <span>
            {selectedForApproval.length} bài đã chọn · tối đa 200 bài mỗi lượt
          </span>
          <Action
            className="primary small"
            disabled={!selectedForApproval.length}
            run={async () => {
              setBulkResult(
                await api("/reviews/approve", { items: selectedForApproval }),
              );
              setSelectedForApproval([]);
            }}
            refresh={refresh}
          >
            Duyệt các bài đã chọn
          </Action>
        </div>
      )}
      <BulkResult
        result={bulkResult}
        items={state.items}
        close={() => setBulkResult(null)}
      />
      {!item ? (
        <Empty title="Chưa có nội dung trong bộ lọc">
          Tạo video trong Lô sản xuất để bắt đầu duyệt bài.
        </Empty>
      ) : (
        <div className="review-grid">
          <section className="panel review-list">
            {items.map((i) => (
              <div className="review-choice" key={i.id}>
                <input
                  type="checkbox"
                  aria-label={
                    "Duyệt " + i.product.name + " biến thể " + i.variant
                  }
                  disabled={
                    !!i.approved_id ||
                    !!i.issues.length ||
                    (selectedForApproval.length >= 200 &&
                      !selectedForApproval.some((entry) => entry.id === i.id))
                  }
                  checked={selectedForApproval.some(
                    (entry) => entry.id === i.id,
                  )}
                  onChange={(event) =>
                    setSelectedForApproval((old) =>
                      event.target.checked
                        ? [...old, { id: i.id, version: i.version }]
                        : old.filter((entry) => entry.id !== i.id),
                    )
                  }
                />
                <button
                  className={item.id === i.id ? "active" : ""}
                  onClick={() => setSelected(i.id)}
                >
                  <strong>{i.product.name}</strong>
                  <small>
                    {i.channel} · Biến thể {i.variant}
                  </small>
                  <Badge
                    value={
                      i.approved_id
                        ? "done"
                        : i.issues.length
                          ? "unknown"
                          : "queued"
                    }
                  >
                    {i.approved_id
                      ? "Đã duyệt"
                      : i.issues.length
                        ? "Chờ đủ dữ liệu"
                        : "Chờ duyệt"}
                  </Badge>
                </button>
              </div>
            ))}
          </section>
          <section className="panel review-video">
            {item.video ? (
              <video controls src={"/media/" + item.video} />
            ) : (
              <Empty title="Đang chờ video">
                Mở Lô sản xuất để bổ sung tư liệu và dựng.
              </Empty>
            )}
            <h2>{item.product.name}</h2>
            <p className="preserve">{item.caption || "Chưa có caption."}</p>
            <div className="meta-line">
              {item.channel} · {item.id}
            </div>
            <a
              href={item.affiliate_url || item.product.url}
              target="_blank"
              rel="noreferrer"
            >
              {item.affiliate_url ? "Mở link affiliate ↗" : "Mở sản phẩm ↗"}
            </a>
            <p>
              SubID <code>{item.subid || "Chưa nhập"}</code>
            </p>
          </section>
          <section className="panel review-actions">
            <h2>Kiểm tra và duyệt</h2>
            {item.issues.map((i) => (
              <p className="error-text" key={i}>
                ○ {i}
              </p>
            ))}
            {!item.issues.length && (
              <p className="success">Video và link đã sẵn sàng để duyệt.</p>
            )}
            <Action
              className="primary full"
              disabled={item.issues.length > 0 || !!item.approved_id}
              run={() =>
                api("/items/" + item.id + "/approve", { version: item.version })
              }
              refresh={refresh}
            >
              {item.approved_id
                ? "Đã duyệt phiên bản này"
                : "Duyệt phiên bản hiện tại"}
            </Action>
            <hr />
            <h3>Đăng tay</h3>
            {item.approved_id && (
              <a
                className="button full"
                href={"/api/items/" + item.id + "/export"}
              >
                ↓ Tải bộ đăng tay (.zip)
              </a>
            )}
            <Field label="URL bài đã đăng">
              <input
                placeholder="https://…"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
              />
            </Field>
            <Field label="Sản phẩm gắn trên bài">
              <select value={tag} onChange={(e) => setTag(e.target.value)}>
                <option value="unknown">Chưa xác nhận</option>
                <option value="tagged">Đã gắn đúng sản phẩm này</option>
                <option value="missing">Cần gắn sản phẩm</option>
              </select>
            </Field>
            <Action
              disabled={!item.approved_id}
              run={async () => {
                await api("/posts", { item_id: item.id, url, tag_status: tag });
                setUrl("");
              }}
              refresh={refresh}
            >
              Ghi nhận bài đã đăng
            </Action>
            <hr />
            <details>
              <summary>Gửi Muse đăng / lên lịch</summary>
              <Field label="Kết nối API Muse">
                <select
                  value={publish.connection_id}
                  onChange={(e) =>
                    setPublish({ ...publish, connection_id: e.target.value })
                  }
                >
                  <option value="">Chọn cổng đã kiểm tra</option>
                  {state.connections
                    .filter((c) => c.kind === "publish")
                    .map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                        {c.checked ? " · Đã kiểm tra" : ""}
                      </option>
                    ))}
                </select>
              </Field>
              <Field label="Tài khoản / trang đích trên Muse">
                <input
                  value={publish.account}
                  onChange={(e) =>
                    setPublish({ ...publish, account: e.target.value })
                  }
                />
              </Field>
              <Field label="Cách đăng">
                <select
                  value={publish.mode}
                  onChange={(e) =>
                    setPublish({ ...publish, mode: e.target.value })
                  }
                >
                  <option value="now">Đăng ngay trên {item.channel}</option>
                  <option value="scheduled">
                    Lên lịch trên {item.channel}
                  </option>
                </select>
              </Field>
              {publish.mode === "scheduled" && (
                <Field label="Lịch đăng · giờ Việt Nam (UTC+7)">
                  <input
                    type="datetime-local"
                    value={publish.date}
                    onChange={(e) =>
                      setPublish({ ...publish, date: e.target.value })
                    }
                  />
                </Field>
              )}
              <Field label="Câu lệnh bổ sung cho Muse">
                <textarea
                  value={publish.instruction}
                  onChange={(e) =>
                    setPublish({ ...publish, instruction: e.target.value })
                  }
                  placeholder="Ví dụ: đăng trên trang đã chọn, giữ nguyên caption…"
                />
              </Field>
              <Action
                className="primary full"
                disabled={!item.approved_id || !publish.connection_id}
                run={() =>
                  api("/publish", {
                    ...publish,
                    item_id: item.id,
                    scheduled_at: publish.date
                      ? publish.date + ":00+07:00"
                      : null,
                  })
                }
                refresh={refresh}
              >
                Gửi yêu cầu cho Muse
              </Action>
            </details>
          </section>
        </div>
      )}
      <section className="panel below">
        <div className="panel-heading">
          <h2>Bài đã ghi nhận và yêu cầu đăng</h2>
          <span>{state.posts.length} bài</span>
        </div>
        {!state.posts.length ? (
          <p className="empty-inline">Chưa ghi nhận bài đăng.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Nội dung</th>
                  <th>Kênh / tài khoản</th>
                  <th>Trạng thái</th>
                  <th>Sản phẩm</th>
                  <th>Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {state.posts.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <code>{p.item_id}</code>
                      {p.error && (
                        <small className="error-text">{p.error}</small>
                      )}
                    </td>
                    <td>
                      {p.channel}
                      <small>{p.account || "Đăng tay"}</small>
                      {p.scheduled_at && (
                        <small>
                          {new Date(p.scheduled_at).toLocaleString("vi-VN", {
                            timeZone: "Asia/Ho_Chi_Minh",
                          })}
                        </small>
                      )}
                    </td>
                    <td>
                      <Badge value={p.status} />
                    </td>
                    <td>
                      {p.tag_status === "tagged"
                        ? "Đã gắn"
                        : p.tag_status === "missing"
                          ? "Cần gắn"
                          : "Chưa xác minh"}
                    </td>
                    <td>
                      {p.url && /^https?:\/\//.test(p.url) && (
                        <a target="_blank" rel="noreferrer" href={p.url}>
                          Mở bài ↗
                        </a>
                      )}
                      {p.method === "gateway" && (
                        <Action
                          className="small"
                          run={() => api("/posts/" + p.id + "/check", {})}
                          refresh={refresh}
                        >
                          Kiểm tra trạng thái
                        </Action>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}
function Comments({ state, refresh }) {
  const [form, setForm] = useState({ post_id: "", text: "", external_id: "" });
  const [replies, setReplies] = useState({});
  return (
    <>
      <header className="page-head">
        <div>
          <p className="eyebrow">BÌNH LUẬN</p>
          <h1>Đúng câu hỏi, đúng sản phẩm.</h1>
          <p className="subheading">
            Soạn và sao chép phản hồi từ link gắn với bài đăng.
          </p>
        </div>
      </header>
      <div className="two-column">
        <section className="panel padded">
          <h2>Thêm bình luận</h2>
          <Field label="Bài nguồn">
            <select
              value={form.post_id}
              onChange={(e) => setForm({ ...form, post_id: e.target.value })}
            >
              <option value="">Chọn bài đã ghi nhận</option>
              {state.posts
                .filter((p) => p.status === "published")
                .map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.channel} · {p.url || p.external_id || p.id}
                  </option>
                ))}
            </select>
          </Field>
          <Field label="Mã bình luận (nếu có)">
            <input
              value={form.external_id}
              onChange={(e) =>
                setForm({ ...form, external_id: e.target.value })
              }
            />
          </Field>
          <Field label="Nội dung">
            <textarea
              rows="5"
              value={form.text}
              onChange={(e) => setForm({ ...form, text: e.target.value })}
              placeholder="Ví dụ: Cho mình xin link sản phẩm"
            />
          </Field>
          <Action
            className="primary"
            run={async () => {
              await api("/comments", form);
              setForm({ ...form, text: "", external_id: "" });
            }}
            refresh={refresh}
            disabled={!form.post_id || !form.text}
          >
            Chuẩn bị câu trả lời
          </Action>
          <p className="footnote">
            Tự đọc và gửi bình luận cần cổng kênh riêng. Hiện dùng luồng nhập và
            sao chép để duyệt.
          </p>
        </section>
        <section>
          {!state.comments.length ? (
            <Empty title="Chưa có bình luận">
              Ghi nhận một bài đã đăng rồi thêm bình luận để soạn câu trả lời.
            </Empty>
          ) : (
            state.comments.map((c) => (
              <article className="panel padded comment" key={c.id}>
                <div className="row between">
                  <strong>“{c.text}”</strong>
                  <Badge value={c.status} />
                </div>
                {c.reason && <p className="error-text">{c.reason}</p>}
                <Field label="Câu trả lời">
                  <textarea
                    rows="3"
                    value={replies[c.id] ?? c.reply}
                    onChange={(e) =>
                      setReplies({ ...replies, [c.id]: e.target.value })
                    }
                  />
                </Field>
                <div className="row">
                  <Action
                    run={async () => {
                      const reply = replies[c.id] ?? c.reply;
                      await api("/comments/" + c.id, { reply }, "PUT");
                      await navigator.clipboard.writeText(reply);
                    }}
                    refresh={refresh}
                  >
                    Lưu và sao chép
                  </Action>
                  <Action
                    disabled={c.status === "sent_manual"}
                    run={() =>
                      api(
                        "/comments/" + c.id,
                        { reply: replies[c.id] ?? c.reply, sent: true },
                        "PUT",
                      )
                    }
                    refresh={refresh}
                  >
                    Xác nhận đã gửi tay
                  </Action>
                </div>
              </article>
            ))
          )}
        </section>
      </div>
    </>
  );
}
function Reports({ state, refresh }) {
  const [form, setForm] = useState({
    source: "Shopee Affiliate",
    period: "",
    csv: "",
  });
  const [filter, setFilter] = useState("");
  const reports = state.reports.filter(
    (r) => !filter || (filter === "unmatched" ? !r.item_id : !!r.item_id),
  );
  const sum = (key) =>
    state.reports.reduce((total, r) => total + (r[key] || 0), 0);
  return (
    <>
      <header className="page-head">
        <div>
          <p className="eyebrow">BÁO CÁO</p>
          <h1>Theo dõi nội dung đến đơn hàng.</h1>
          <p className="subheading">
            Đối chiếu SubID từ báo cáo của bạn với từng biến thể.
          </p>
        </div>
        <button
          onClick={() =>
            download(
              "record_id,subid,clicks,orders,commission_vnd\n",
              "bao-cao-mau.csv",
            )
          }
        >
          Tải mẫu báo cáo
        </button>
      </header>
      <section className="metrics">
        <div>
          <span>Lượt nhấp đã nhập</span>
          <strong>{num(sum("clicks"))}</strong>
        </div>
        <div>
          <span>Đơn hàng đã nhập</span>
          <strong>{num(sum("orders"))}</strong>
        </div>
        <div>
          <span>Hoa hồng đã nhập</span>
          <strong>{money(sum("commission_vnd"))}</strong>
        </div>
        <div>
          <span>Dòng chưa khớp</span>
          <strong>{state.reports.filter((r) => !r.item_id).length}</strong>
        </div>
      </section>
      <section className="panel padded">
        <div className="form-grid">
          <Field label="Nguồn báo cáo">
            <input
              value={form.source}
              onChange={(e) => setForm({ ...form, source: e.target.value })}
            />
          </Field>
          <Field label="Kỳ báo cáo">
            <input
              placeholder="Ví dụ: 2026-12 · Tổng theo SubID"
              value={form.period}
              onChange={(e) => setForm({ ...form, period: e.target.value })}
            />
          </Field>
          <Field label="Tệp CSV">
            <input
              type="file"
              accept=".csv"
              onChange={async (e) => {
                if (e.target.files[0])
                  setForm({ ...form, csv: await e.target.files[0].text() });
              }}
            />
          </Field>
        </div>
        <Action
          className="primary"
          disabled={!form.csv}
          run={async () => {
            const r = await api("/reports/import", form);
            window.dispatchEvent(
              new CustomEvent("notice", {
                detail: { message: "Đã đối chiếu " + r.imported + " dòng." },
              }),
            );
          }}
          refresh={refresh}
        >
          Nhập và đối chiếu
        </Action>
        <p className="footnote">
          Cùng nguồn, kỳ và record_id (hoặc SubID) sẽ cập nhật dòng đã có. Tách
          kỳ dữ liệu rõ ràng để tránh cộng chồng báo cáo.
        </p>
      </section>
      <section className="panel below">
        <div className="panel-heading">
          <h2>Kết quả đối chiếu</h2>
          <select value={filter} onChange={(e) => setFilter(e.target.value)}>
            <option value="">Tất cả dòng</option>
            <option value="matched">Đã khớp</option>
            <option value="unmatched">Chưa đối chiếu</option>
          </select>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>SubID / Nội dung</th>
                <th>Nguồn / kỳ</th>
                <th>Lượt nhấp</th>
                <th>Đơn hàng</th>
                <th>Hoa hồng</th>
                <th>Đối chiếu</th>
              </tr>
            </thead>
            <tbody>
              {reports.map((r) => (
                <tr key={r.id}>
                  <td>
                    <code>{r.subid || "Thiếu SubID"}</code>
                    <small>{r.item_id}</small>
                  </td>
                  <td>
                    {r.source}
                    <small>{r.period}</small>
                  </td>
                  <td>{num(r.clicks)}</td>
                  <td>{num(r.orders)}</td>
                  <td>{money(r.commission_vnd)}</td>
                  <td>{r.reason || "Đã khớp nội dung"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!reports.length && (
            <p className="empty-inline">
              Chưa có dữ liệu báo cáo trong bộ lọc.
            </p>
          )}
        </div>
      </section>
    </>
  );
}
function Settings({ state, refresh }) {
  const [connection, setConnection] = useState(null);
  const [prompts, setPrompts] = useState(state.prompts);
  const [checkResults, setCheckResults] = useState({});
  const newConnection = () =>
    setConnection({
      name: "",
      kind: "text",
      provider: "openai-compatible",
      base_url: "https://api.openai.com/v1",
      model: "",
      api_key: "",
    });
  return (
    <>
      <header className="page-head">
        <div>
          <p className="eyebrow">CÀI ĐẶT</p>
          <h1>Công cụ của bạn, một nơi quản lý.</h1>
          <p className="subheading">
            Kết nối API và chọn mẫu prompt cho những lô tiếp theo.
          </p>
        </div>
        <button className="primary" onClick={newConnection}>
          ＋ Thêm kết nối
        </button>
      </header>
      <section className="connection-grid">
        {state.connections.map((c) => (
          <article className="panel connection-card" key={c.id}>
            <div className="row between">
              <span className="provider-icon">
                {c.kind === "publish" ? "M" : "AI"}
              </span>
              <Badge value={c.checked ? "done" : "unknown"}>
                {c.checked ? "Đã kiểm tra" : "Chưa kiểm tra"}
              </Badge>
            </div>
            <h2>{c.name}</h2>
            <p>
              {kinds[c.kind]} · {c.model || "Muse Gateway"}
            </p>
            <small>{c.base_url}</small>
            <p className="footnote">
              API key{" "}
              {c.has_key ? "•••••••• · Đã lưu trên máy chủ" : "Chưa cài"}
            </p>
            <div className="row">
              <Action
                run={async () => {
                  const r = await api("/connections/" + c.id + "/check", {});
                  setCheckResults({ ...checkResults, [c.id]: r.message });
                }}
                refresh={refresh}
              >
                Kiểm tra kết nối
              </Action>
              <button onClick={() => setConnection({ ...c, api_key: "" })}>
                Sửa
              </button>
            </div>
            {checkResults[c.id] && (
              <p className="success">{checkResults[c.id]}</p>
            )}
          </article>
        ))}
        {!state.connections.length && (
          <Empty
            title="Kết nối API đầu tiên"
            action={<button onClick={newConnection}>Thêm kết nối</button>}
          >
            Thêm API viết, tạo ảnh, giọng đọc hoặc cổng Muse. Luồng nhập file và
            dựng FFmpeg sử dụng được trước khi cài API.
          </Empty>
        )}
      </section>
      <section className="panel padded below">
        <h2>Prompt mặc định</h2>
        <p className="muted">
          Mỗi video có thể sửa riêng. Lưu tại đây sẽ áp dụng khi tạo lô mới.
        </p>
        {Object.entries(kinds)
          .filter(([k]) => k !== "publish")
          .map(([kind, label]) => (
            <Field key={kind} label={label}>
              <textarea
                rows="4"
                value={prompts[kind]}
                onChange={(e) =>
                  setPrompts({ ...prompts, [kind]: e.target.value })
                }
              />
            </Field>
          ))}
        <Action
          className="primary"
          run={() => api("/settings", { prompts })}
          refresh={refresh}
        >
          Lưu mẫu prompt
        </Action>
      </section>
      <section className="panel padded below">
        <h2>Thêm cổng kết nối bằng AI</h2>
        <p>
          Tài liệu hợp đồng dữ liệu và mã khung nằm trong{" "}
          <code>docs/CONNECTORS.md</code> và <code>connectors/template.py</code>
          . Cổng Muse dùng upload video kèm JSON gồm nền tảng, tài khoản,
          caption, sản phẩm, lệnh và lịch đăng.
        </p>
        <p className="footnote">
          Chỉ cổng được đăng ký ở máy chủ mới xuất hiện trong danh sách. Nhà
          cung cấp cần hỗ trợ đúng các trường của cổng đã chọn.
        </p>
      </section>
      {connection && (
        <Modal
          title={connection.id ? "Sửa kết nối API" : "Thêm kết nối API"}
          close={() => setConnection(null)}
        >
          <Field label="Tên kết nối">
            <input
              value={connection.name}
              onChange={(e) =>
                setConnection({ ...connection, name: e.target.value })
              }
            />
          </Field>
          <Field label="Chức năng">
            <select
              value={connection.kind}
              onChange={(e) => {
                const kind = e.target.value;
                setConnection({
                  ...connection,
                  kind,
                  provider:
                    kind === "publish" ? "muse-gateway" : "openai-compatible",
                  base_url:
                    kind === "publish" ? "" : "https://api.openai.com/v1",
                });
              }}
            >
              {Object.entries(kinds).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Loại cổng">
            <input readOnly value={connection.provider} />
          </Field>
          <Field
            label="API base URL"
            hint="Dùng HTTPS. Tool gọi các endpoint tương ứng của cổng đã chọn."
          >
            <input
              value={connection.base_url}
              placeholder="https://api.example.com/v1"
              onChange={(e) =>
                setConnection({ ...connection, base_url: e.target.value })
              }
            />
          </Field>
          {connection.kind !== "publish" && (
            <Field label="Model">
              <input
                value={connection.model}
                onChange={(e) =>
                  setConnection({ ...connection, model: e.target.value })
                }
                placeholder="Model mà tài khoản của bạn có quyền sử dụng"
              />
            </Field>
          )}
          {connection.kind === "speech" && (
            <label className="check">
              <input
                type="checkbox"
                checked={!!connection.speech_instructions}
                onChange={(e) =>
                  setConnection({
                    ...connection,
                    speech_instructions: e.target.checked,
                  })
                }
              />{" "}
              Model hỗ trợ chỉ dẫn giọng (instructions)
            </label>
          )}
          <Field
            label="API key"
            hint={
              connection.id
                ? "Để trống để giữ khóa đã lưu."
                : "Khóa được mã hóa và chỉ đọc ở máy chủ."
            }
          >
            <input
              type="password"
              autoComplete="new-password"
              value={connection.api_key}
              onChange={(e) =>
                setConnection({ ...connection, api_key: e.target.value })
              }
            />
          </Field>
          <Action
            className="primary full"
            run={async () => {
              await api("/connections", connection);
              setConnection(null);
            }}
            refresh={refresh}
          >
            Lưu kết nối
          </Action>
        </Modal>
      )}
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
