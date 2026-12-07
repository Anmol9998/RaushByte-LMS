import { Link, useLocation, useNavigate } from "react-router-dom";
import { motion, useReducedMotion } from "motion/react";
import "../styles/NotFound.css";
import "../components/Navbar"
import Navbar from "../components/Navbar";
import Footer from "../components/Footer";

// motion.a doesn't understand `to`, so wrap the router Link instead
const MotionLink = motion.create(Link);

function NotFound() {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const reduceMotion = useReducedMotion();

  // Numerals are SVG strokes, so the 4, 0 and 4 share one baseline and weight.
  // These must be applied to motion.path / motion.ellipse (not plain elements).
  const draw = (delay) =>
    reduceMotion
      ? {}
      : {
          initial: { pathLength: 0, opacity: 0 },
          animate: { pathLength: 1, opacity: 1 },
          transition: {
            pathLength: { duration: 0.8, delay, ease: [0.65, 0, 0.35, 1] },
            opacity: { duration: 0.01, delay },
          },
        };

  const fade = (delay) =>
    reduceMotion
      ? {}
      : {
          initial: { opacity: 0, y: 8 },
          animate: { opacity: 1, y: 0 },
          transition: { duration: 0.45, delay, ease: "easeOut" },
        };

  return (
    <>
      <Navbar className="notfound-navbar" />
      <div className="notfound-spacer" />
      <main className="notfound-main">
        
        <div className="notfound-center">
          <svg
            viewBox="0 0 300 100"
            role="img"
            aria-label="Error 404"
            className="notfound-svg"
          >
            <motion.path
              d="M50 92 V8 L14 66 H66"
              className="notfound-stroke notfound-stroke-heading"
              {...draw(0)}
            />
            <motion.ellipse
              cx="150"
              cy="50"
              rx="30"
              ry="42"
              className="notfound-stroke notfound-stroke-accent"
              {...draw(0.35)}
            />
            <motion.path
              d="M262 92 V8 L226 66 H278"
              className="notfound-stroke notfound-stroke-heading"
              {...draw(0.7)}
            />
          </svg>

          <motion.h1 className="notfound-heading" {...fade(1.2)}>
            We can’t find that page
          </motion.h1>

          <motion.p className="notfound-desc" {...fade(1.3)}>
            The link may be broken, or the page may have moved. Check the address
            or head back to somewhere familiar.
          </motion.p>

          {/* Show exactly what was requested so typos are easy to spot */}
          <motion.p className="notfound-pathname" {...fade(1.4)}>
            {pathname}
          </motion.p>

          <motion.div className="notfound-actions" {...fade(1.5)}>
            <button
              type="button"
              onClick={() => navigate(-1)}
              className="notfound-btn notfound-btn-outline"
            >
              Go back
            </button>

            <MotionLink
              to="/"
              whileHover={reduceMotion ? undefined : { scale: 1.03 }}
              whileTap={reduceMotion ? undefined : { scale: 0.98 }}
              transition={{ duration: 0.2 }}
              className="notfound-btn notfound-btn-accent"
            >
              Go to home page
            </MotionLink>
          </motion.div>
        </div>
      </main>
      <Footer />
    </>
  );
}

export default NotFound;